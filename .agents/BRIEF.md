# Brief: Autoinstall-YAML

Stage 1 of the three-stage machine rebuild: Ubuntu 26.04 LTS autoinstall files for the dev laptop and the headless
server. Stage 2 is `dotfiles`, stage 3 is `agentic-workspace`.

## Map
```text
Autoinstall-YAML/
├── Autoinstall.yaml         laptop (Latitude 5400); the boot short URL points at its raw copy on main
├── Autoinstall-server.yaml  headless server (Macmini7,1)
├── PLAN.md                  three-stage rebuild: ownership, decisions, work items, runbook
├── README.md                boot instructions and verification record
├── tests/                   runs the server enable-wifi helper against stubbed commands
└── .github/workflows/       CI: header and top-level key check, helper test
```

## Check
`head -1 Autoinstall.yaml | grep -qx '#cloud-config' && head -1 Autoinstall-server.yaml | grep -qx '#cloud-config'`

## Do not edit
1. Nothing is generated. `main` is live: every merge changes what the next laptop install fetches.

## Rules
1. Each file starts with `#cloud-config` and has a single top-level `autoinstall:` key.
2. Stage 1 owns only what must exist before first login; apps and configuration belong in `dotfiles`.
3. Test in a VM before merging a change to what gets installed. Never commit a password hash or key.
