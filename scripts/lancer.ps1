# Démarre le serveur MCP, le backend et le frontend. Ctrl+C arrête uniquement ces processus.

$ErrorActionPreference = "Continue"
$Racine = Split-Path -Parent $PSScriptRoot
$Ports = @(
    @{ Nom = "MCP"; Port = 8001 },
    @{ Nom = "backend"; Port = 8000 },
    @{ Nom = "frontend"; Port = 5173 }
)
$ProcessusLances = @()
$script:CodeSortie = 0

if (-not ([System.Management.Automation.PSTypeName]"ResolvitArret").Type) {
    Add-Type -TypeDefinition @"
using System;
public static class ResolvitArret {
    public static volatile bool Demande;
    public static void Armer() {
        Console.CancelKeyPress += (sender, args) => {
            args.Cancel = true;
            Demande = true;
        };
    }
}
"@
}

function Get-Python {
    $venv = Join-Path $Racine ".venv\Scripts\python.exe"
    if (Test-Path $venv) {
        return $venv
    }
    return "python"
}

function Test-PortOccupe([int]$Port) {
    $ecoutes = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($ecoutes) {
        return $true
    }
    foreach ($hote in @("127.0.0.1", "::1")) {
        $client = $null
        try {
            $client = New-Object System.Net.Sockets.TcpClient
            $client.Connect($hote, $Port)
            return $true
        } catch {
            # Personne n'écoute sur cette adresse.
        } finally {
            if ($client) {
                $client.Dispose()
            }
        }
    }
    return $false
}

function Test-ProcessusVivant($proc) {
    if (-not $proc) {
        return $false
    }
    return [bool](Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)
}

function Wait-Port([int]$Port, [int]$Secondes = 90) {
    $limite = (Get-Date).AddSeconds($Secondes)
    while ((Get-Date) -lt $limite) {
        if (Test-PortOccupe $Port) {
            return $true
        }
        Start-Sleep -Milliseconds 300
    }
    return $false
}

function Get-Descendants([int]$ProcessId) {
    $ids = @($ProcessId)
    $enfants = Get-CimInstance Win32_Process -Filter "ParentProcessId=$ProcessId" -ErrorAction SilentlyContinue
    foreach ($enfant in $enfants) {
        $ids += Get-Descendants -ProcessId $enfant.ProcessId
    }
    return $ids
}

function Stop-Arbre([int]$ProcessId) {
    $ids = Get-Descendants -ProcessId $ProcessId
    foreach ($id in ($ids | Sort-Object -Descending -Unique)) {
        Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
    }
}

function Stop-ServicesLances {
    foreach ($proc in $script:ProcessusLances) {
        if ($proc) {
            Stop-Arbre -ProcessId $proc.Id
        }
    }
}

function Start-ServiceResolvit([string]$Fichier, [string[]]$Arguments, [string]$Dossier) {
    $proc = Start-Process -FilePath $Fichier -ArgumentList $Arguments -WorkingDirectory $Dossier -PassThru -NoNewWindow
    $script:ProcessusLances += $proc
    return $proc
}

try {
    [ResolvitArret]::Armer()
} catch {
    # Sans console, Ctrl+C suit le comportement de l'hôte.
}

try {
    foreach ($service in $Ports) {
        if (Test-PortOccupe $service.Port) {
            Write-Host "Le port $($service.Port) ($($service.Nom)) est déjà occupé. Arrêtez le programme qui l'utilise, puis relancez. Aucun processus n'a été arrêté."
            $script:CodeSortie = 1
            return
        }
    }

    $python = Get-Python
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $node) {
        $node = Get-Command node -ErrorAction SilentlyContinue
    }
    if (-not $node) {
        Write-Host "Node.js est introuvable. Installez-le, puis relancez."
        $script:CodeSortie = 1
        return
    }
    $vite = Join-Path $Racine "frontend\node_modules\vite\bin\vite.js"
    if (-not (Test-Path $vite)) {
        Write-Host "Les dépendances du frontend manquent. Dans frontend/, lancez npm install."
        $script:CodeSortie = 1
        return
    }

    Write-Host "Démarrage du serveur MCP sur le port 8001…"
    $mcp = Start-ServiceResolvit $python @("-m", "mcp_server") $Racine
    Write-Host "Démarrage du backend sur le port 8000…"
    $backend = Start-ServiceResolvit $python @("-m", "uvicorn", "backend.main:app", "--port", "8000") $Racine
    Write-Host "Démarrage du frontend sur le port 5173…"
    $frontend = Start-ServiceResolvit $node.Source @($vite) (Join-Path $Racine "frontend")

    foreach ($service in $Ports) {
        if (-not (Wait-Port $service.Port)) {
            Write-Host "Le $($service.Nom) n'écoute pas le port $($service.Port)."
            $script:CodeSortie = 1
            return
        }
    }

    Write-Host "ResolvIT est prêt."
    Write-Host "  MCP       http://127.0.0.1:8001/mcp"
    Write-Host "  Backend   http://127.0.0.1:8000"
    Write-Host "  Frontend  http://localhost:5173"
    Write-Host "Appuyez sur Ctrl+C pour tout arrêter."

    while (-not [ResolvitArret]::Demande) {
        foreach ($proc in @($mcp, $backend, $frontend)) {
            if (-not (Test-ProcessusVivant $proc)) {
                Write-Host "Un service s'est arrêté tout seul. Arrêt des autres services lancés par ce script."
                $script:CodeSortie = 1
                return
            }
        }
        Start-Sleep -Milliseconds 400
    }
} catch [System.Management.Automation.PipelineStoppedException] {
    # Ctrl+C : le finally arrête uniquement les processus lancés ici.
} finally {
    if ($script:ProcessusLances.Count -gt 0) {
        Write-Host "Arrêt des services lancés par ce script."
        Stop-ServicesLances
    }
    # Quitte même si PowerShell attend encore des processus enfants.
    [Environment]::Exit($script:CodeSortie)
}
