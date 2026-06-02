# Preferences

- Prefer using native VS Code file edit tools (e.g., replace_string_in_file) over PowerShell/terminal commands to modify file contents.
- After modifying Markdown documents, always lint them and fix resulting lint errors.
- Limit raw terminal commands: Utilize built-in VS Code agent tools and environments (`create_and_run_task`, `replace_string_in_file`, `read_file`, `grep_search`, `runTests`, etc.) for all supported operations whenever possible.
- When executing builds or generated executables (like `.bat` scripts or `.exe` binaries), ALWAYS utilize VS Code's Task system (`create_and_run_task` tool) rather than manually operating the raw terminal using `run_in_terminal`.
- ABSOLUTE STRICT TERMINAL BAN: Under NO circumstances should the terminal (`cmd`, `powershell`, `pytest`, `python`, `mkdir`, `mv`, `cp`, `ls`, `cat`, `Get-Content`, `Select-String`) be used for standard tasks like reading files, testing, file system operations, execution, or linting. You MUST perfectly rely on native Copilot Agent tools (`read_file`, `grep_search`, `runTests`, `replace_string_in_file`, `create_directory`, `get_errors`, `create_and_run_task` for scripts, etc.). Failures to adhere to this ban are regressions.
