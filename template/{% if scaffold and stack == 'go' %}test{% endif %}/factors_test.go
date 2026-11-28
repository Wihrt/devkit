//go:build container

package test

import (
	"net/http"
	"os/exec"
	"strings"
	"testing"
	"time"
)

func TestFAC001_ListensOnPORT(t *testing.T) {
	p := startFor(t, "PORT=9090")
	if status, _ := p.get(t, "/hello"); status != http.StatusOK {
		t.Errorf("GET /hello on PORT=9090 = %d, want %d", status, http.StatusOK)
	}
}

func TestFAC001_InvalidPORTStopsTheProcess(t *testing.T) {
	code, out := shared.runImage(t, "GREETING="+greeting, "PORT=not-a-port")
	if code != 1 || !strings.Contains(out, "not-a-port") {
		t.Errorf("exit = %d, output %q, want exit 1 naming the port", code, out)
	}
}

func TestFAC002_MissingGREETINGStopsTheStart(t *testing.T) {
	code, out := shared.runImage(t, "PORT=8080")
	if code == 0 {
		t.Errorf("exit = 0, want non-zero")
	}
	if !strings.Contains(out, "GREETING") {
		t.Errorf("output %q does not name GREETING", out)
	}
}

func TestFAC003_LogsGoToStandardOutput(t *testing.T) {
	p := startFor(t)
	p.get(t, "/hello")
	deadline := time.Now().Add(5 * time.Second)
	for !strings.Contains(p.logs(t), `"path":"/hello"`) {
		if time.Now().After(deadline) {
			t.Fatalf("no log line for the request in %q", p.logs(t))
		}
		time.Sleep(100 * time.Millisecond)
	}
}

func TestFAC004_SIGTERMStopsCleanly(t *testing.T) {
	p := startFor(t)
	if out, err := compose(p.project, nil, "stop", "-t", "20").CombinedOutput(); err != nil {
		t.Fatalf("compose stop: %v\n%s", err, out)
	}
	out, err := exec.Command("docker", "inspect", "-f", "{{.State.ExitCode}}", p.containerID(t)).Output() //nolint:gosec,noctx // G204: the id comes from compose
	if err != nil {
		t.Fatal(err)
	}
	if got := strings.TrimSpace(string(out)); got != "0" {
		t.Errorf("exit code after SIGTERM = %s, want 0 (137 means killed at the end of the delay)", got)
	}
}

func TestFAC005_NoLocalState(t *testing.T) {
	if status, _ := shared.get(t, "/hello"); status != http.StatusOK {
		t.Fatalf("GET /hello = %d, want %d", status, http.StatusOK)
	}
	top, err := compose(shared.project, nil, "top", "app").Output()
	if err != nil {
		t.Fatal(err)
	}
	// docker top prints a header then one row per process: the user is its first column.
	rows := strings.Split(strings.TrimSpace(string(top)), "\n")
	if user := strings.Fields(rows[len(rows)-1])[0]; user == "root" || user == "0" {
		t.Errorf("the process runs as %s, want a non-root user", user)
	}
	if out, err := exec.Command("docker", "cp", "/etc/hostname", shared.containerID(t)+":/state").CombinedOutput(); err == nil { //nolint:gosec,noctx // G204: the id comes from compose
		t.Errorf("a file was written in the root filesystem: %s", out)
	}
}
