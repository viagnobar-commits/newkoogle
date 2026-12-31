set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
printf '%s\n' 'LIBRARY KERNEL32.dll' EXPORTS GetModuleFileNameW SetCurrentDirectoryW GetSystemDirectoryW CreateProcessW WaitForSingleObject GetExitCodeProcess ExitProcess >"$work/k.def"
awk 'NR>2 {print ".globl "$1"\n"$1": ret"}' "$work/k.def" | as -o "$work/defs.o"
ld -mi386pep --dll "$work/defs.o" -e 0 --out-implib "$work/kernel32.a" "$work/k.def" -o "$work/unused.dll"
gcc -c -fshort-wchar -mabi=ms -maccumulate-outgoing-args -fno-asynchronous-unwind-tables -ffreestanding -fno-stack-protector -fno-ident -Os tools/neulbom_start.c -o "$work/start.o"
ld -mi386pep -e entry --subsystem console --dynamicbase --nxcompat "$work/start.o" "$work/kernel32.a" -o Neulbom.exe
