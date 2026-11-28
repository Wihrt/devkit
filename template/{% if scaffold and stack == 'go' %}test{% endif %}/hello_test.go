//go:build container

package test

import (
	"net/http"
	"testing"
)

func TestHello_AnswersTheGreeting(t *testing.T) {
	status, body := shared.get(t, "/hello")
	if status != http.StatusOK || body != greeting {
		t.Errorf("GET /hello = %d %q, want %d %q", status, body, http.StatusOK, greeting)
	}
}
