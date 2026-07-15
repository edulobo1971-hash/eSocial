import subprocess

ps_script = (
    "Get-ChildItem Cert:\\CurrentUser\\My | "
    "Select-Object Subject, Issuer, Thumbprint, NotAfter, HasPrivateKey | "
    "ForEach-Object { [PSCustomObject]@{ "
    "subject=$_.Subject; "
    "issuer=$_.Issuer; "
    "thumbprint=$_.Thumbprint; "
    "not_after=$_.NotAfter.ToString('s'); "
    "has_private_key=[bool]$_.HasPrivateKey "
    "} } | ConvertTo-Json -Depth 3"
)

for shell in ["powershell", "pwsh"]:
    try:
        r = subprocess.run(
            [shell, "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        print("shell:", shell, "rc:", r.returncode, "out_len:", len(r.stdout), "err_len:", len(r.stderr))
        if r.stdout:
            print(r.stdout[:400])
        if r.stderr:
            print("stderr:", r.stderr[:400])
    except Exception as exc:  # noqa: BLE001
        print("shell:", shell, "exc:", type(exc).__name__, str(exc))
