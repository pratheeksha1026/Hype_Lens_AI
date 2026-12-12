from datetime import datetime, timezone
import os, re
def get_market_snapshot(symbol):
    symbol=(symbol or "").strip().upper()
    if not symbol: return {"status":"not_requested","message":"No ticker supplied; financial check was not requested."}
    if not re.fullmatch(r"[A-Z0-9.^=_-]{1,20}",symbol):
        return {"status":"unavailable","message":"Ticker format is invalid."}
    provider=os.getenv("MARKET_DATA_PROVIDER","yfinance").lower()
    if provider!="yfinance":
        return {"status":"unavailable","message":f"Configured provider '{provider}' is not implemented; no data fabricated."}
    try:
        import yfinance as yf
        hist=yf.Ticker(symbol).history(period="3mo",interval="1d",auto_adjust=False)
        if hist is None or hist.empty or len(hist)<7:
            return {"status":"unavailable","source":"Yahoo Finance via yfinance","timestamp":datetime.now(timezone.utc).isoformat(),"message":"Insufficient history returned."}
        close=hist["Close"].dropna(); vol=hist["Volume"].dropna()
        latest=float(close.iloc[-1]); previous=float(close.iloc[-2])
        base_vol=float(vol.iloc[:-1].tail(20).mean()) if len(vol)>1 else 0
        latest_vol=float(vol.iloc[-1]) if len(vol) else 0
        change=(latest-previous)/previous*100 if previous else 0
        ratio=latest_vol/base_vol if base_vol else None
        return {"status":"available","ticker":symbol,"latest_close":round(latest,2),
          "daily_change_pct":round(change,2),"latest_volume":int(latest_vol),
          "average_volume":int(base_vol),"volume_ratio":round(ratio,2) if ratio is not None else None,
          "price_signal":"unusual" if abs(change)>=8 else "not_unusual",
          "volume_signal":"unusual" if ratio is not None and ratio>=2.5 else "not_unusual",
          "source":"Yahoo Finance via yfinance","timestamp":datetime.now(timezone.utc).isoformat(),
          "message":"Historical market snapshot only; it does not verify promotional claims or establish manipulation."}
    except Exception as exc:
        return {"status":"unavailable","source":"Yahoo Finance via yfinance","timestamp":datetime.now(timezone.utc).isoformat(),
          "message":f"Market data unavailable ({type(exc).__name__}). Content screening remains available."}
def verify_claims(symbol):
    return {"status":"unavailable","source":"Official NSE/BSE disclosures not connected in this prototype",
      "timestamp":datetime.now(timezone.utc).isoformat(),
      "explanation":"No official disclosure feed is configured. Claims are marked unavailable rather than fabricated."}
