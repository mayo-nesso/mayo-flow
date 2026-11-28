# taskcli

Small CLI that keeps tasks with tags in a JSON file. Standard library only.

    python3 -m taskcli add "water plants" --tag home
    python3 -m taskcli list
    python3 -m taskcli list --tag home

Tasks are stored in `tasks.json` in the current directory. Use
`--file PATH` before the command to pick another file.

Run the tests with `python3 -m unittest`.
