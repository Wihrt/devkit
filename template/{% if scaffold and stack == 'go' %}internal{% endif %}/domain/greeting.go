// Package domain holds the rules of the service. It imports the standard library only.
package domain

import (
	"errors"
	"strings"
)

// ErrEmptyGreeting is returned when the greeting has no text.
var ErrEmptyGreeting = errors.New("greeting is empty")

// Greeting is the text the service greets with.
type Greeting string

// NewGreeting returns the greeting for text, which must not be blank.
func NewGreeting(text string) (Greeting, error) {
	if strings.TrimSpace(text) == "" {
		return "", ErrEmptyGreeting
	}
	return Greeting(text), nil
}
