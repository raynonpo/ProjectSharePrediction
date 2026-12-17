import yfinance as yf
import pandas as pd
file="YTL.csv"
def get_latest_price():
    
    shares={"YTL": "4677.KL"}
    ticker = yf.Ticker(shares["YTL"])
    newStock = ticker.history(
        period="1d",
        interval="1d",
        auto_adjust=False
    )
    
    return newStock

def merge_data(existing, incoming):
    merged = pd.concat(
        [existing, incoming],
        ignore_index=True
    )
    return 

historical_data = pd.read_csv(file)
NewData=get_latest_price()
df = pd.concat([historical_data, NewData], ignore_index=True)
df.to_csv(file, index = False)
