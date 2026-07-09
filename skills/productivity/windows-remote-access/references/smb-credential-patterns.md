# SMB Credential Format Reference

Tested patterns against `100.83.188.5` (KOMMAU, Windows, WORKGROUP).

## Formats that produced NT_STATUS_LOGON_FAILURE

| Command | Notes |
|---------|-------|
| `smbclient -L //IP -U "user@domain.com" --password "pass"` | Direct email-as-username |
| `smbclient -L //IP -U "DOMAIN\\user" --password "pass"` | DOMAIN escaped with `\\` |
| `smbclient -L //IP -U "user" --password "pass"` | Bare username, no domain |
| `smbclient -L //IP -U "user@domain.com"` *(heredoc password)* | Interactive password prompt |

## NetBIOS output (confirmed Windows)
```
KOMMAU          <20> -         B <ACTIVE>    # File Server service
KOMMAU          <00> -         B <ACTIVE>    # Workstation service
WORKGROUP       <00> - <GROUP> B <ACTIVE>    # Domain/Workgroup
```

## Open ports on target
- 135 (epmap / DCE/RPC) — always present on Windows
- 139 (netbios-ssn) — legacy, often disabled on newer builds
- 445 (microsoft-ds) — SMB, main channel

## Probable causes of Microsoft account SMB failure
1. The Windows machine was offline or had no path to Microsoft's auth servers.
2. The local profile was created with a Microsoft account but SMB netlogon uses the cached credential, which requires the machine to have synced with the Microsoft account at least once while online.
3. UAC remote restriction — even admin accounts get a filtered token over the network. Only the built-in `Administrator` gets full admin rights over SMB.
