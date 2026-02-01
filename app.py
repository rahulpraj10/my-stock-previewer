import requests
import pandas as pd
from flask import Flask, render_template, request
import io
import pickle

app = Flask(__name__)

# URL of the raw PKL file
PKL_URL = 'https://raw.githubusercontent.com/rahulpraj10/my-stock-tracker/main/StockData/stock_master.pkl'

def get_stock_data():
    try:
        response = requests.get(PKL_URL)
        response.raise_for_status()
        
        # Load the data from the content of the response
        # Using io.BytesIO to treat the byte stream as a file
        data = pd.read_pickle(io.BytesIO(response.content))
        
        return data
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

@app.route('/')
def index():
    df = get_stock_data()
    
    # Default values
    page = request.args.get('page', 1, type=int)
    symbol_filter = request.args.get('symbol', '').strip()
    timestamp_filter = request.args.get('timestamp', '').strip()
    page_size = 15

    error_msg = None
    total_pages = 1
    
    if df is not None:
        # data cleaning: ensure columns exist before filtering to avoid errors
        # Assuming 'symbol' and 'timestamp' are the column names. 
        # If the case is different in the PKL, we might need to adjust.
        # Let's inspect column names if possible or handle gracefully.
        # For now, assuming lower case match or exact match based on user request.
        # Common convention: column names might be capitalized. 
        
        # 1. Filtering
        if symbol_filter:
            # Try to find a 'symbol' column (case insensitive search for column name)
            col_map = {c.lower(): c for c in df.columns}
            if 'symbol' in col_map:
                df = df[df[col_map['symbol']].astype(str).str.contains(symbol_filter, case=False, na=False)]
            elif 'Symbol' in df.columns: # fallback explicit check
                 df = df[df['Symbol'].astype(str).str.contains(symbol_filter, case=False, na=False)]
        
        if timestamp_filter:
            col_map = {c.lower(): c for c in df.columns}
            if 'timestamp' in col_map:
                df = df[df[col_map['timestamp']].astype(str).str.contains(timestamp_filter, case=False, na=False)]
            elif 'Date' in df.columns: # Common alternative
                df = df[df['Date'].astype(str).str.contains(timestamp_filter, case=False, na=False)]

        # 2. Pagination
        total_rows = len(df)
        total_pages = (total_rows + page_size - 1) // page_size
        
        # Clamp page number
        page = max(1, min(page, total_pages)) if total_pages > 0 else 1
        
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        
        df_page = df.iloc[start_idx:end_idx].copy() # Copy to avoid SettingWithCopyWarning
        
        # 3. Add Serial Number
        # Calculate start number for this page
        start_sno = start_idx + 1
        # Create a range of numbers and insert as first column
        df_page.insert(0, 'S.No', range(start_sno, start_sno + len(df_page)))
        
        table_html = df_page.to_html(classes='table table-dark table-hover table-striped', index=False, border=0)
        
        return render_template(
            'index.html', 
            table_html=table_html,
            current_page=page,
            total_pages=total_pages,
            symbol_filter=symbol_filter,
            timestamp_filter=timestamp_filter,
            error=None
        )
    else:
        return render_template('index.html', error="Failed to load stock data. Please check the console for details.")

if __name__ == '__main__':
    app.run(debug=True)
