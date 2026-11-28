//go:build container

package test

import (
	"fmt"
	"os"
	"os/exec"
	"os/signal"
	"syscall"
	"testing"
)

var shared *product // the product every test may use, started by the parent process

// TestMain runs twice. The parent starts the product, runs this same test binary as a child
// (BOUNDARY_CHILD=1) that alone runs the tests, then ends the product: a panic or a failed
// test in the child cannot skip the teardown, which would leak the container and its network.
func TestMain(m *testing.M) {
	if os.Getenv("BOUNDARY_CHILD") == "1" {
		shared = &product{project: os.Getenv("BOUNDARY_PROJECT"), url: os.Getenv("BOUNDARY_URL")}
		os.Exit(m.Run())
	}
	os.Exit(parent())
}

func parent() int {
	project := newProject()
	defer stop(project)
	p, err := start(project)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}

	child := exec.Command(os.Args[0], os.Args[1:]...) //nolint:gosec,noctx // G204: re-runs this test binary
	child.Env = append(os.Environ(), "BOUNDARY_CHILD=1", "BOUNDARY_PROJECT="+p.project, "BOUNDARY_URL="+p.url)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	signals := make(chan os.Signal, 1)
	signal.Notify(signals, os.Interrupt, syscall.SIGTERM)
	if err := child.Start(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	go func() {
		for sig := range signals {
			_ = child.Process.Signal(sig)
		}
	}()
	if err := child.Wait(); err != nil {
		return child.ProcessState.ExitCode()
	}
	return 0
}
