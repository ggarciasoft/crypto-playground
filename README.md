# Crypto Playground

Streamlit-based crypto DCA tool with an exchange-agnostic core and a Binance adapter.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Set API keys as environment variables (Binance):

```powershell
$env:BINANCE_API_KEY = "..."
$env:BINANCE_API_SECRET = "..."
```

Optional (use Binance testnet or custom base URL):

```powershell
$env:BINANCE_BASE_URL = "https://testnet.binance.vision"
```

Run the local scheduler:

```powershell
python run_scheduler.py
```
