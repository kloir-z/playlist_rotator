# Windows PowerShell deployment script for Raspberry Pi
param(
    [Parameter(Mandatory=$true)]
    [string]$RaspberryPiHost,
    
    [Parameter(Mandatory=$true)]
    [string]$Username,
    
    [Parameter(Mandatory=$false)]
    [string]$KeyFile = "$env:USERPROFILE\.ssh\id_rsa"
)

$ErrorActionPreference = "Stop"

Write-Host "🚀 Deploying playlist-rotator to Raspberry Pi..." -ForegroundColor Green

# Check if SSH key exists
if (!(Test-Path $KeyFile)) {
    Write-Host "❌ SSH key not found at $KeyFile" -ForegroundColor Red
    Write-Host "Please generate SSH key with: ssh-keygen -t rsa -b 4096" -ForegroundColor Yellow
    exit 1
}

# Project settings
$ProjectName = "playlist-rotator"
# Current directory (not used in script but kept for potential future use)
# $LocalPath = Get-Location
$RemotePath = "/srv/$ProjectName"
$ServiceName = "$ProjectName.service"

Write-Host "📦 Testing SSH connection..." -ForegroundColor Yellow
ssh -i "$KeyFile" -o ConnectTimeout=5 "$Username@$RaspberryPiHost" "echo 'Connection successful'"
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ SSH connection failed" -ForegroundColor Red
    exit 1
}

Write-Host "⏹️  Stopping service on Raspberry Pi..." -ForegroundColor Yellow
ssh -i "$KeyFile" "$Username@$RaspberryPiHost" "sudo systemctl stop $ServiceName 2>/dev/null || true"

Write-Host "📋 Uploading files to Raspberry Pi..." -ForegroundColor Yellow
# Upload production files only
scp -i "$KeyFile" "app_production.py" "pyproject.toml" "uv.lock" "${Username}@${RaspberryPiHost}:${RemotePath}/"

# Upload service file
scp -i "$KeyFile" "deploy/$ServiceName" "${Username}@${RaspberryPiHost}:/tmp/"

# Create data directory if it doesn't exist (but don't overwrite)
Write-Host "📂 Ensuring data directory exists..." -ForegroundColor Yellow
ssh -i "$KeyFile" "$Username@$RaspberryPiHost" "mkdir -p ${RemotePath}/data"

Write-Host "🐍 Setting up Python environment on Raspberry Pi..." -ForegroundColor Yellow
ssh -i "$KeyFile" "$Username@$RaspberryPiHost" @"
cd ${RemotePath}
# Add uv to PATH if not already available
export PATH=\"\$HOME/.local/bin:\$PATH\"
# Only sync if lock file changed or venv doesn't exist
if [ ! -d ".venv" ] || [ "uv.lock" -nt ".venv" ]; then
    uv sync --frozen
else
    echo "Virtual environment is up to date"
fi
sudo mkdir -p data
sudo chown -R ${Username}:${Username} data
sudo chmod 755 data
"@

Write-Host "⚙️  Installing service..." -ForegroundColor Yellow
ssh -i "$KeyFile" "$Username@$RaspberryPiHost" @"
sudo mv /tmp/$ServiceName /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable $ServiceName
sudo systemctl start $ServiceName
"@

Write-Host "✅ Checking service status..." -ForegroundColor Green
ssh -i "$KeyFile" "$Username@$RaspberryPiHost" "sudo systemctl status $ServiceName --no-pager"

Write-Host ""
Write-Host "🎉 Deployment complete!" -ForegroundColor Green
Write-Host "📊 Service is running on Raspberry Pi" -ForegroundColor Cyan
Write-Host ""
Write-Host "🧪 Test the API:" -ForegroundColor Yellow
Write-Host "curl -X POST http://${RaspberryPiHost}:5000/playlists/chill \\" -ForegroundColor Gray
Write-Host '  -H "Content-Type: application/json" \' -ForegroundColor Gray
Write-Host '  -d "{\"playlists\":\"Chill Mix 1\nChill Mix 2\nChill Mix 3\"}"' -ForegroundColor Gray
Write-Host ""
Write-Host "curl http://${RaspberryPiHost}:5000/playlists/chill/recommend" -ForegroundColor Gray