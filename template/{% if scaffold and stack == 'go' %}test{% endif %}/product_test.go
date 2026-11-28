//go:build container

// Package test holds the boundary tests: they run the container image the repository's
// compose.yaml builds. This file is the only one that starts the product.
package test

import (
	"crypto/rand"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// greeting is the value the tests give the product's mandatory variable GREETING.
const greeting = "Hello from the boundary tests"

// product is one started instance of the application: one Compose project of its own.
type product struct {
	project string
	url     string
}

func repoRoot() string {
	wd, err := os.Getwd() // go test runs in the package directory
	if err != nil {
		panic(err)
	}
	return filepath.Dir(wd)
}

// newProject returns a Compose project name no other run shares.
func newProject() string {
	run := os.Getenv("GITHUB_RUN_ID") + os.Getenv("CI_JOB_ID")
	return strings.ToLower(fmt.Sprintf("boundary-%s-%s", run, rand.Text()[:8]))
}

// compose runs docker compose on the instrumented product (compose.cover.yaml).
func compose(project string, env []string, args ...string) *exec.Cmd {
	root := repoRoot()
	base := []string{
		"compose", "-p", project,
		"-f", filepath.Join(root, "compose.yaml"), "-f", filepath.Join(root, "compose.cover.yaml"),
	}
	cmd := exec.Command("docker", append(base, args...)...) //nolint:gosec,noctx // G204: the tests choose the arguments; teardown must outlive a test context
	cmd.Dir = root
	cmd.Env = append(os.Environ(), env...)
	return cmd
}

// start builds and starts the product with env added, and waits until it answers.
func start(project string, env ...string) (*product, error) {
	env = append([]string{"GREETING=" + greeting, "APP_PORT=0"}, env...)
	if out, err := compose(project, env, "up", "-d", "--build", "--wait").CombinedOutput(); err != nil {
		return nil, fmt.Errorf("compose up: %w\n%s", err, out)
	}
	port := "8080"
	for _, kv := range env {
		if v, ok := strings.CutPrefix(kv, "PORT="); ok {
			port = v
		}
	}
	out, err := compose(project, env, "port", "app", port).Output()
	if err != nil {
		return nil, fmt.Errorf("compose port: %w", err)
	}
	host := strings.TrimSpace(string(out))
	p := &product{project: project, url: "http://127.0.0.1:" + host[strings.LastIndex(host, ":")+1:]}
	return p, p.waitUntilAnswering()
}

func (p *product) waitUntilAnswering() error {
	deadline := time.Now().Add(30 * time.Second)
	for {
		resp, err := http.Get(p.url + "/hello") //nolint:gosec,noctx // G107: the URL is the product's own
		if err == nil {
			_ = resp.Body.Close()
			return nil
		}
		if time.Now().After(deadline) {
			return fmt.Errorf("the product does not answer: %w", err)
		}
		time.Sleep(200 * time.Millisecond)
	}
}

// stop ends the product with SIGTERM, so that it writes its coverage, then removes everything it made.
func stop(project string) {
	for _, args := range [][]string{
		{"stop", "-t", "20"},
		{"down", "-v", "--remove-orphans", "--rmi", "local"},
	} {
		if out, err := compose(project, nil, args...).CombinedOutput(); err != nil {
			fmt.Fprintf(os.Stderr, "compose %s: %v\n%s", args[0], err, out)
		}
	}
}

// startFor starts a product for one test and removes it when the test ends.
func startFor(t *testing.T, env ...string) *product {
	t.Helper()
	project := newProject()
	t.Cleanup(func() { stop(project) })
	p, err := start(project, env...)
	if err != nil {
		t.Fatal(err)
	}
	return p
}

// get returns the status and body of GET path.
func (p *product) get(t *testing.T, path string) (int, string) {
	t.Helper()
	resp, err := http.Get(p.url + path) //nolint:gosec,noctx // G107: the URL is the product's own
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = resp.Body.Close() }()
	body, err := io.ReadAll(resp.Body)
	if err != nil {
		t.Fatal(err)
	}
	return resp.StatusCode, string(body)
}

// logs returns what the container wrote on its output.
func (p *product) logs(t *testing.T) string {
	t.Helper()
	out, err := compose(p.project, nil, "logs", "--no-log-prefix", "app").CombinedOutput()
	if err != nil {
		t.Fatalf("compose logs: %v\n%s", err, out)
	}
	return string(out)
}

// containerID returns the id of the app container, running or not.
func (p *product) containerID(t *testing.T) string {
	t.Helper()
	out, err := compose(p.project, nil, "ps", "-a", "-q", "app").Output()
	if err != nil || len(out) == 0 {
		t.Fatalf("compose ps: %v", err)
	}
	return strings.TrimSpace(string(out))
}

// runImage runs the image the product was built from, alone, with exactly the variables env
// (the container has no others), and returns its exit code and output.
func (p *product) runImage(t *testing.T, env ...string) (int, string) {
	t.Helper()
	images, err := compose(p.project, nil, "config", "--images").Output()
	if err != nil {
		t.Fatalf("compose config: %v", err)
	}
	args := []string{
		"run", "--rm", "--read-only", "--cap-drop", "ALL",
		"-e", "GOCOVERDIR=/cover", "-v", filepath.Join(repoRoot(), ".tdd", "cover-raw", "service") + ":/cover",
	}
	for _, kv := range env {
		args = append(args, "-e", kv)
	}
	args = append(args, strings.Fields(string(images))[0])
	out, err := exec.Command("docker", args...).CombinedOutput() //nolint:gosec,noctx // G204: the tests choose the arguments
	var exit *exec.ExitError
	if errors.As(err, &exit) {
		return exit.ExitCode(), string(out)
	}
	if err != nil {
		t.Fatalf("docker run: %v\n%s", err, out)
	}
	return 0, string(out)
}
