// Neulbom Windows portable launcher. No shell or installed Python required.
package main

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

const version = "40.5-rc1"

func commandArgs(args []string) ([]string, error) {
	mode := "--core-only"
	noBrowser := false
	for _, a := range args {
		switch a {
		case "--check":
			mode = "--check"
		case "--core-only", "--embedded":
			// Legacy compatibility. Bundled Python is always used.
		case "--no-browser":
			noBrowser = true
		default:
			return nil, fmt.Errorf("unsupported option: %s", a)
		}
	}
	out := []string{"-X", "utf8", "-u", "nk_windows_quickstart.py", mode}
	if noBrowser {
		out = append(out, "--no-browser")
	}
	return out, nil
}

func controlledEnv(base string, inherited []string) []string {
	drop := map[string]bool{"PYTHONHOME": true, "PYTHONPATH": true, "PYTHONUTF8": true, "NK_LAN_MODE": true, "NK_START_LOG": true, "NK_PYTHON_MODE": true}
	var env []string
	for _, item := range inherited {
		key, _, _ := strings.Cut(item, "=")
		if !drop[strings.ToUpper(key)] {
			env = append(env, item)
		}
	}
	return append(env, "PYTHONUTF8=1", "NK_PYTHON_MODE=bundled", "NK_START_LOG="+filepath.Join(base, "NEULBOM_START_LOG.txt"))
}

func requiredFile(path string) error {
	info, e := os.Stat(path)
	if e != nil {
		return e
	}
	if !info.Mode().IsRegular() {
		return fmt.Errorf("not a regular file: %s", path)
	}
	return nil
}

func run(args []string) int {
	if len(args) == 1 && (args[0] == "--version" || args[0] == "--help") {
		fmt.Printf("Neulbom %s portable launcher; options: --check --no-browser\n", version)
		return 0
	}
	pyArgs, e := commandArgs(args)
	if e != nil {
		fmt.Fprintln(os.Stderr, e)
		return 2
	}
	self, e := os.Executable()
	if e != nil {
		fmt.Fprintln(os.Stderr, e)
		return 1
	}
	base := filepath.Dir(self)
	python := filepath.Join(base, "runtime", "windows-x64", "python.exe")
	for _, path := range []string{python, filepath.Join(base, "nk_windows_quickstart.py")} {
		if e = requiredFile(path); e != nil {
			fmt.Fprintln(os.Stderr, "Missing bundled file; extract the entire Neulbom ZIP into a new folder:", e)
			return 1
		}
	}
	cmd := exec.Command(python, pyArgs...)
	cmd.Dir = base
	cmd.Env = controlledEnv(base, os.Environ())
	cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr
	if e = cmd.Run(); e != nil {
		var exit *exec.ExitError
		if errors.As(e, &exit) {
			return exit.ExitCode()
		}
		fmt.Fprintln(os.Stderr, "Launch failed:", e)
		return 1
	}
	return 0
}
func main() { os.Exit(run(os.Args[1:])) }
