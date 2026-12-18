import os
import sys
import smtplib
import pandas as pd
import yfinance as yf
from email.message import EmailMessage
from dotenv import load_dotenv
import time
import random
load_dotenv()

# Configuration
CSV_FILE = "YTL.csv"
TICKER = "4677.KL"  # YTL on Bursa Malaysia
THRESHOLD = 1.5
NUMERIC_COLUMNS = ["Open", "High", "Low", "Close", "Adj Close"]


def fetch_new_data(
    ticker: str,
    max_retries: int = 5,
    base_delay: int = 5
) -> pd.DataFrame:

    """Retrieve the latest 1 day of data with retry handling."""

    for attempt in range(max_retries):

        try:
            print(
                f"Fetching {ticker} "
                f"(Attempt {attempt + 1}/{max_retries})"
            )

            tk = yf.Ticker(ticker)

            df = tk.history(
                period="1d",
                interval="1d",
                auto_adjust=False,
                timeout=30
            )

            if df.empty:
                raise ValueError(
                    f"No data returned for ticker '{ticker}'"
                )

            df = df.reset_index()
            df["Date"] = pd.to_datetime(df["Date"])

            print(
                f"Fetched new_data for {ticker}:\n"
                f"{df.to_string(index=False)}\n"
            )

            return df

        except Exception as e:

            if attempt == max_retries - 1:
                raise RuntimeError(
                    f"Failed to fetch {ticker} "
                    f"after {max_retries} attempts: {e}"
                ) from e

            delay = (
                base_delay * (2 ** attempt)
                + random.uniform(1, 5)
            )

            print(
                f"Request failed: {e}\n"
                f"Retrying in {delay:.2f} seconds..."
            )

            time.sleep(delay)

    return pd.DataFrame()


def load_existing_data(path: str) -> pd.DataFrame:
    """Retrieve previously saved data from the CSV file, if it exists."""
    if not os.path.exists(path):
        print(f"{path} not found - starting with an empty dataset.\n")
        return pd.DataFrame()
    df = pd.read_csv(path, parse_dates=["Date"])
    print(f"Retrieved existing data from {path} ({len(df)} rows).\n")
    return df


def check_threshold(new_data: pd.DataFrame, threshold: float = THRESHOLD):
    """Check whether new_data contains any value more than the threshold."""
    alerts = []
    for _, row in new_data.iterrows():
        for col in NUMERIC_COLUMNS:
            if col not in new_data.columns:
                continue
            val = row[col]
            if pd.notna(val) and float(val) < threshold:
                alerts.append((col, float(val)))
    return alerts


def send_email_alert(message: str):
    """Optional email notification using SMTP environment variables, if configured."""
    smtp_server = os.getenv("SMTP_SERVER")
    smtp_port = os.getenv("SMTP_PORT")
    smtp_user = os.getenv("SMTP_USERNAME")
    smtp_pass = os.getenv("SMTP_PASSWORD")
    alert_from = os.getenv("ALERT_SENDER")
    alert_to = os.getenv("ALERT_RECIPIENT")

    if not all([smtp_server, smtp_port, smtp_user, smtp_pass, alert_from, alert_to]):
        print("SMTP env vars not fully configured - skipping email notification.\n")
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = "YTL Stock Alert - Value Exceeds Threshold"
        msg["From"] = alert_from
        msg["To"] = alert_to
        msg.set_content(message)

        with smtplib.SMTP(smtp_server, int(smtp_port)) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        print("Email notification sent successfully.\n")
    except Exception as exc:
        print(f"Failed to send email notification: {exc}\n")


def notify(alerts):
    """Prompt notification if any value from new_data is less than the threshold."""
    if not alerts:
        print(f"Notification: No value in new_data is more than {THRESHOLD}.\n")
        return

    print("=== NOTIFICATION: value(s) from new_data exceed threshold ===")
    lines = [f"Threshold: {THRESHOLD}"]
    for col, val in alerts:
        line = f"NOTIFICATION: {col} value {val} from new_data is more than {THRESHOLD}"
        print(line)
        lines.append(line)
    print("============================================================\n")

    # send_email_alert("\n".join(lines))


def merge_data(existing: pd.DataFrame, new_data: pd.DataFrame) -> pd.DataFrame:
    """Merge new_data with retrieved data, keeping the latest record per date."""
    combined = pd.concat([existing, new_data], ignore_index=True)
    if "Date" in combined.columns and len(combined) > 0:
        combined = combined.drop_duplicates(subset=["Date"], keep="last")
        combined = combined.sort_values("Date").reset_index(drop=True)
    return combined


def save_data(path: str, df: pd.DataFrame):
    """Save the merged data back to the CSV file."""
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} rows to {path}.")


def main():
    try:
        # 1. Retrieve new data from Yahoo Finance
        new_data = fetch_new_data(TICKER)

        # 2. Check if new_data contains a value more than 1.5 and prompt notification
        alerts = check_threshold(new_data, THRESHOLD)
        notify(alerts)

        # 3. Retrieve existing data and merge with new_data
        existing = load_existing_data(CSV_FILE)
        merged = merge_data(existing, new_data)

        # 4. Save data to YTL.csv
        save_data(CSV_FILE, merged)

    except Exception as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
