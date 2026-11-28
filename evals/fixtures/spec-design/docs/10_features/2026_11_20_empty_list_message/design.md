# Design brief: empty list message

## What the user sees

    $ taskcli list --tag garden
    ~ nothing on the list ~

## Rules

- The line reads exactly `~ nothing on the list ~`: lower case, one space
  inside each tilde.
- Plain text, no color, no indent, no trailing period.
- It is the only line of output.
