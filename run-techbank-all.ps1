$ErrorActionPreference = "Stop"

$root = "C:\Users\lakho\Documents\techbankglobal"
$pythonPath = Join-Path $root "JobPortalAIAgents"
$javaPath = Join-Path $root "techbankglobal-jobs"
$angularPath = Join-Path $root "techbank-angular"

# Validate project folders
foreach ($path in @($pythonPath, $javaPath, $angularPath)) {
    if (-not (Test-Path $path)) {
        throw "Project folder not found: $path"
    }
}

# Validate application launch files
if (-not (Test-Path (Join-Path $pythonPath "venv\Scripts\python.exe"))) {
    throw "Python virtual environment not found."
}
if (-not (Test-Path (Join-Path $javaPath "mvnw.cmd"))) {
    throw "Java Maven wrapper not found."
}
if (-not (Test-Path (Join-Path $angularPath "node_modules"))) {
    throw "Angular node_modules not found. Run npm install in the Angular folder first."
}

# Check required ports
foreach ($port in @(8000, 8080, 4200)) {
    $listener = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($listener) {
        throw "Port $port is already in use. Stop the existing application before launching."
    }
}

# Java database configuration
if (-not $env:DB_USER) { $env:DB_USER = "techbank" }
if (-not $env:DB_URL) {
    $env:DB_URL = "jdbc:postgresql://localhost:5432/techbank_global?currentSchema=java_app"
}
if (-not $env:JOBS_ADMIN_USER) { $env:JOBS_ADMIN_USER = "admin" }

function Set-SecretEnvironmentVariable {
    param([string]$VariableName, [string]$Prompt)

    $secure = Read-Host $Prompt -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)

    try {
        [Environment]::SetEnvironmentVariable(
            $VariableName,
            [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer),
            "Process"
        )
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        $secure.Dispose()
    }
}

if (-not $env:DB_PASSWORD) {
    Set-SecretEnvironmentVariable "DB_PASSWORD" "Enter PostgreSQL techbank password"
}

if (-not $env:JOBS_ADMIN_PASSWORD) {
    Set-SecretEnvironmentVariable "JOBS_ADMIN_PASSWORD" "Enter Java admin password (minimum 16 characters)"
}

if ($env:JOBS_ADMIN_PASSWORD.Length -lt 16) {
    throw "Java admin password must contain at least 16 characters."
}

Write-Host "`nStarting TechBank Global applications..." -ForegroundColor Cyan

# Python FastAPI
Start-Process powershell.exe `
    -WorkingDirectory $pythonPath `
    -ArgumentList '-NoExit', '-Command', '& .\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000'

Write-Host "Python FastAPI launch requested." -ForegroundColor Green

# Java Spring Boot
Start-Process powershell.exe `
    -WorkingDirectory $javaPath `
    -ArgumentList '-NoExit', '-Command', '& .\mvnw.cmd spring-boot:run'

Write-Host "Java Spring Boot launch requested." -ForegroundColor Green

# Angular frontend
Start-Process powershell.exe `
    -WorkingDirectory $angularPath `
    -ArgumentList '-NoExit', '-Command', 'npm start -- --host 127.0.0.1'

Write-Host "Angular launch requested." -ForegroundColor Green

Write-Host "`nAll three application windows have been opened." -ForegroundColor Green

Write-Host "`nApplication addresses:"
Write-Host "Python:  http://127.0.0.1:8000"
Write-Host "Java:    http://localhost:8080"
Write-Host "Angular: http://localhost:4200"

Write-Host "`nPython health: http://127.0.0.1:8000/health"
