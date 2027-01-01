
$ErrorActionPreference = "Stop"

# =========================================================
# TECHBANK GLOBAL - START ALL APPLICATIONS
# Windows PowerShell 5.1
# =========================================================

$root = "C:\Users\lakho\Documents\techbankglobal"
$pythonPath = Join-Path $root "JobPortalAIAgents"
$javaPath = Join-Path $root "techbankglobal-jobs"
$angularPath = Join-Path $root "techbank-angular"

$pythonExe = Join-Path $pythonPath ".venv\Scripts\python.exe"
$mavenWrapper = Join-Path $javaPath "mvnw.cmd"

$pythonProcess = $null
$javaProcess = $null
$angularProcess = $null

# =========================================================
# 1. CHECK PROJECT FILES AND TOOLS
# =========================================================

Write-Host "`n[1/7] Checking project files and tools..." -ForegroundColor Cyan

foreach ($path in @($pythonPath, $javaPath, $angularPath)) {
    if (-not (Test-Path $path)) {
        throw "Missing folder: $path"
    }
}

if (-not (Test-Path $pythonExe)) {
    throw "Python environment missing: $pythonExe"
}

if (-not (Test-Path $mavenWrapper)) {
    throw "Maven wrapper missing: $mavenWrapper"
}

if (-not (Test-Path (Join-Path $angularPath "node_modules"))) {
    throw "Angular dependencies missing. Run npm install."
}

foreach ($tool in @("java", "node", "npm")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "$tool is not installed or not available in PATH."
    }
}

Write-Host "Project files and tools OK." -ForegroundColor Green

# =========================================================
# 2. CHECK PYTHON AND FASTAPI ROUTES
# Compatible with FastAPI 0.166.0+
# =========================================================

Write-Host "`n[2/7] Checking Python and FastAPI..." -ForegroundColor Cyan

$checkFile = Join-Path $pythonPath "_startup_check.py"

@'
import sys
import sqlalchemy
import fastapi
import uvicorn
import app.main as m

from fastapi.routing import APIRoute

print("Python:", sys.executable)
print("FastAPI:", fastapi.__version__)
print("SQLAlchemy:", sqlalchemy.__version__)
print("Main file:", m.__file__)

# Validate source Job Tracker router.
job_routes = [
    route for route in m.job_router.routes
    if isinstance(route, APIRoute)
]

search_routes = [
    route for route in job_routes
    if route.path == "/api/jobs/search"
    and "GET" in (route.methods or set())
]

detail_routes = [
    route for route in job_routes
    if route.path == "/api/jobs/{job_id}"
    and "GET" in (route.methods or set())
]

assert len(search_routes) == 1, (
    f"Expected one GET /api/jobs/search; found {len(search_routes)}"
)

assert len(detail_routes) == 1, (
    f"Expected one GET /api/jobs/{{job_id}}; found {len(detail_routes)}"
)

assert job_routes.index(search_routes[0]) < job_routes.index(detail_routes[0]), (
    "Job search route must precede job detail route."
)

# Validate effective FastAPI application through OpenAPI.
# FastAPI 0.166.0 may use deferred _IncludedRouter entries
# instead of exposing individual APIRoute objects in app.routes.

schema = m.app.openapi()

assert "/api/jobs/search" in schema.get("paths", {}), (
    "GET /api/jobs/search missing from FastAPI application."
)

assert "get" in schema["paths"]["/api/jobs/search"], (
    "GET method missing from job search endpoint."
)

print("Job router routes:", len(job_routes))
print("Search endpoint: REGISTERED")
print("Job detail endpoint: REGISTERED")
print("Application registration: VERIFIED THROUGH OPENAPI")
print("Route ordering: PASSED")
print("Python validation: PASSED")
'@ | Set-Content -Path $checkFile -Encoding ASCII

try {
    & $pythonExe $checkFile

    if ($LASTEXITCODE -ne 0) {
        throw "Python validation failed. Check app/main.py."
    }
}
finally {
    Remove-Item $checkFile -Force -ErrorAction SilentlyContinue
}

Write-Host "Python validation OK." -ForegroundColor Green

# =========================================================
# 3. CHECK PORTS AND POSTGRESQL
# =========================================================

Write-Host "`n[3/7] Checking ports and PostgreSQL..." -ForegroundColor Cyan

foreach ($port in @(8000, 8080, 4200)) {
    $listener = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue

    if ($listener) {
        $ids = ($listener | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
        throw "Port $port is already in use. Process ID(s): $ids. Stop the existing application first."
    }
}

$pg = Test-NetConnection -ComputerName "localhost" -Port 5432 -WarningAction SilentlyContinue

if (-not $pg.TcpTestSucceeded) {
    throw "PostgreSQL is not reachable on localhost:5432. Start PostgreSQL first."
}

Write-Host "Ports available and PostgreSQL reachable." -ForegroundColor Green

# =========================================================
# 4. JAVA DATABASE AND ADMIN CONFIGURATION
# =========================================================

Write-Host "`n[4/7] Configuring Java credentials..." -ForegroundColor Cyan

if (-not $env:DB_USER) {
    $env:DB_USER = "techbank"
}

if (-not $env:DB_URL) {
    $env:DB_URL = "jdbc:postgresql://localhost:5432/techbank_global?currentSchema=java_app"
}

if (-not $env:JOBS_ADMIN_USER) {
    $env:JOBS_ADMIN_USER = "admin"
}

function Read-SecretVariable {
    param(
        [string]$Name,
        [string]$Prompt
    )

    $secure = Read-Host $Prompt -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)

    try {
        $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
        [Environment]::SetEnvironmentVariable($Name, $value, "Process")
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        $secure.Dispose()
    }
}

if (-not $env:DB_PASSWORD) {
    Read-SecretVariable "DB_PASSWORD" "PostgreSQL techbank password"
}

if (-not $env:JOBS_ADMIN_PASSWORD) {
    Read-SecretVariable "JOBS_ADMIN_PASSWORD" "Java admin password (minimum 16 characters)"
}

if ([string]::IsNullOrWhiteSpace($env:DB_PASSWORD)) {
    throw "PostgreSQL password cannot be empty."
}

if ($env:JOBS_ADMIN_PASSWORD.Length -lt 16) {
    throw "Java admin password must contain at least 16 characters."
}

Write-Host "Java configuration prepared." -ForegroundColor Green

# =========================================================
# 5. START AND VERIFY PYTHON FASTAPI
# =========================================================

Write-Host "`n[5/7] Starting Python FastAPI..." -ForegroundColor Yellow

$pythonCommand = "Set-Location -LiteralPath '$pythonPath'; & '$pythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

$pythonProcess = Start-Process powershell.exe -PassThru `
    -WorkingDirectory $pythonPath `
    -ArgumentList "-NoExit -Command `"$pythonCommand`""

$pythonReady = $false

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 2

    try {
        $health = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 3

        if ($health.status -eq "healthy") {
            $pythonReady = $true
            break
        }
    }
    catch {
    }
}

if (-not $pythonReady) {
    throw "FastAPI did not become healthy within 60 seconds. Check its terminal."
}

# Verify live OpenAPI registration.
$openApi = Invoke-RestMethod "http://127.0.0.1:8000/openapi.json" -TimeoutSec 10
$livePaths = @($openApi.paths.PSObject.Properties | ForEach-Object { $_.Name })

if ($livePaths -notcontains "/api/jobs/search") {
    throw "Live FastAPI is missing /api/jobs/search."
}

if (-not $openApi.paths."/api/jobs/search".get) {
    throw "Live GET /api/jobs/search method is missing."
}

Write-Host "FastAPI health: PASSED." -ForegroundColor Green
Write-Host "Live job search route: REGISTERED." -ForegroundColor Green

# Test the live search endpoint.
Write-Host "Testing live job search API..." -ForegroundColor Yellow

$searchUrl = "http://127.0.0.1:8000/api/jobs/search?status=ACTIVE&page=1&page_size=100"

try {
    $searchResponse = Invoke-WebRequest -Uri $searchUrl -UseBasicParsing -TimeoutSec 20

    if ([int]$searchResponse.StatusCode -eq 200) {
        Write-Host "Job search API: HTTP 200 OK." -ForegroundColor Green
    }
    else {
        Write-Warning "Job search API returned HTTP $([int]$searchResponse.StatusCode)."
    }
}
catch {
    $statusCode = $null

    if ($_.Exception.Response) {
        $statusCode = [int]$_.Exception.Response.StatusCode
    }

    Write-Warning "Job search API runtime test failed. HTTP status: $statusCode"
    Write-Warning "FastAPI is running and its route is registered, but the endpoint needs backend investigation."
}

# =========================================================
# 6. START JAVA AND ANGULAR
# =========================================================

Write-Host "`n[6/7] Starting Java Spring Boot..." -ForegroundColor Yellow

$javaCommand = "Set-Location -LiteralPath '$javaPath'; & '.\mvnw.cmd' spring-boot:run"

$javaProcess = Start-Process powershell.exe -PassThru `
    -WorkingDirectory $javaPath `
    -ArgumentList "-NoExit -Command `"$javaCommand`""

Write-Host "Java terminal launched. PID: $($javaProcess.Id)" -ForegroundColor Green

Write-Host "`nStarting Angular..." -ForegroundColor Yellow

$angularCommand = "Set-Location -LiteralPath '$angularPath'; npm start -- --host 127.0.0.1"

$angularProcess = Start-Process powershell.exe -PassThru `
    -WorkingDirectory $angularPath `
    -ArgumentList "-NoExit -Command `"$angularCommand`""

Write-Host "Angular terminal launched. PID: $($angularProcess.Id)" -ForegroundColor Green

# =========================================================
# 7. VERIFY JAVA AND ANGULAR PORTS
# =========================================================

Write-Host "`n[7/7] Waiting for Java and Angular..." -ForegroundColor Cyan

foreach ($port in @(8080, 4200)) {
    $ready = $false

    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 2

        $connection = Test-NetConnection -ComputerName "127.0.0.1" `
            -Port $port -WarningAction SilentlyContinue

        if ($connection.TcpTestSucceeded) {
            $ready = $true
            break
        }
    }

    if (-not $ready) {
        Write-Warning "Port $port did not become ready within 120 seconds. Check its terminal."
    }
    else {
        Write-Host "Port $port is responding." -ForegroundColor Green
    }
}

# =========================================================
# STARTUP SUMMARY
# =========================================================

Write-Host "`n============================================" -ForegroundColor Cyan
Write-Host "       TECHBANK GLOBAL STARTUP" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan

Write-Host "`nPYTHON FASTAPI"
Write-Host "http://127.0.0.1:8000"
Write-Host "http://127.0.0.1:8000/docs"

Write-Host "`nJAVA SPRING BOOT"
Write-Host "http://localhost:8080"

Write-Host "`nANGULAR FRONTEND"
Write-Host "http://127.0.0.1:4200"

Write-Host "`nPython PID:  $($pythonProcess.Id)"
Write-Host "Java PID:    $($javaProcess.Id)"
Write-Host "Angular PID: $($angularProcess.Id)"

Write-Host "`nStartup sequence completed." -ForegroundColor Green
