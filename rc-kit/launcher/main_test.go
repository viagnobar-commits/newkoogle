package main

import (
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

func TestDefault(t *testing.T) {
	got, err := commandArgs(nil)
	want := []string{"-X", "utf8", "-u", "nk_windows_quickstart.py", "--core-only"}
	if err != nil || !reflect.DeepEqual(got, want) {
		t.Fatalf("%v %v", got, err)
	}
}
func TestCheck(t *testing.T) {
	got, err := commandArgs([]string{"--embedded", "--check", "--no-browser"})
	if err != nil || !reflect.DeepEqual(got, []string{"-X", "utf8", "-u", "nk_windows_quickstart.py", "--check", "--no-browser"}) {
		t.Fatalf("%v %v", got, err)
	}
}
func TestRejectUnexpected(t *testing.T) {
	if _, err := commandArgs([]string{"--lan"}); err == nil {
		t.Fatal("LAN should not be implicit")
	}
	if _, err := commandArgs([]string{"& whoami"}); err == nil {
		t.Fatal("must reject unknown input")
	}
}
func TestEnv(t *testing.T) {
	base := filepath.Join("folder with spaces", "늘봄")
	got := controlledEnv(base, []string{"PATH=x", "pYtHonPaTh=bad", "PYTHONHOME=bad", "NK_LAN_MODE=1", "NK_START_LOG=unrelated"})
	all := strings.Join(got, "\n")
	for _, bad := range []string{"bad", "NK_LAN_MODE=1", "unrelated"} {
		if strings.Contains(all, bad) {
			t.Fatalf("unsafe env: %s", all)
		}
	}
	if !strings.Contains(all, "PATH=x") || !strings.Contains(all, "NK_START_LOG="+filepath.Join(base, "NEULBOM_START_LOG.txt")) {
		t.Fatal(all)
	}
}
func TestRequiredFile(t *testing.T) {
	d := t.TempDir()
	if requiredFile(d) == nil || requiredFile(filepath.Join(d, "missing")) == nil {
		t.Fatal("accepted missing or directory")
	}
	p := filepath.Join(d, "file")
	if err := os.WriteFile(p, []byte("x"), 0600); err != nil {
		t.Fatal(err)
	}
	if requiredFile(p) != nil {
		t.Fatal("valid file rejected")
	}
}
