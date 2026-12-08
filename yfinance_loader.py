import sqlite3
import pandas as pd
import logging
import yfinance as yf
from datetime import datetime, timedelta
import pytz

class Yfinance_Ticker_Loader:
    def __init__(self):
        # Configure logging to write to yfin_tic_load_log.txt
        logging.basicConfig(
            filename='yfin_tic_load_log.txt',
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            filemode='a'
        )
        self.logger = logging.getLogger(__name__)
    
    def ticker_to_load(self, db_path='sqtitulos.db'):
        """Load tickers from database where sourcename='yfinance' and update='y'"""
        try:
            conn = sqlite3.connect(db_path)
            self.logger.info(f"Connected to database: {db_path}")
            
            query = """
            SELECT * FROM tbtitulos 
            WHERE sourcename = 'yfinance' AND "update" = 'y'
            """
            
            df_titulos_update = pd.read_sql_query(query, conn)
            self.logger.info(f"Successfully loaded {len(df_titulos_update)} tickers for update")
            
            conn.close()
            return df_titulos_update
            
        except Exception as e:
            self.logger.error(f"Error in ticker_to_load: {str(e)}")
            if 'conn' in locals():
                conn.close()
            raise e
    
    def ticker_price_data(self, df_titulos_update):
        """Fetch price data from yfinance for each ticker in the DataFrame"""
        all_data = []
        successful_tickers = 0
        
        self.logger.info(f"Starting price data fetch for {len(df_titulos_update)} tickers")
        
        for index, row in df_titulos_update.iterrows():
            try:
                id_titulo = row['id_titulos']
                symbol = row['symbol']
                interval = row['intervalosource']
                period = row['updateperiod']
                
                ticker = yf.Ticker(symbol)
                hist_data = ticker.history(period=period, interval=interval)
                
                if not hist_data.empty:
                    hist_data = hist_data.reset_index()
                    hist_data['id_titulos'] = id_titulo
                    
                    hist_data = hist_data.rename(columns={
                        'Datetime': 'datetime', 'Date': 'datetime',
                        'Open': 'open', 'High': 'high', 'Low': 'low',
                        'Close': 'close', 'Volume': 'volume'
                    })
                    
                    hist_data['datetime'] = pd.to_datetime(hist_data['datetime']).dt.strftime('%Y-%m-%d %H:%M:%S')
                    hist_data = hist_data[['id_titulos', 'datetime', 'open', 'high', 'low', 'close', 'volume']]
                    
                    all_data.append(hist_data)
                    successful_tickers += 1
                    self.logger.info(f"Price data obtained for {symbol} (ID: {id_titulo}) - {len(hist_data)} records")
                else:
                    self.logger.warning(f"No price data available for {symbol} (ID: {id_titulo})")
                
            except Exception as e:
                self.logger.error(f"Error obtaining price data for {symbol} (ID: {id_titulo}): {str(e)}")
        
        if all_data:
            df_titulos_prezos = pd.concat(all_data, ignore_index=True)
            self.logger.info(f"Price DataFrame created with {len(df_titulos_prezos)} records from {successful_tickers} tickers")
            return df_titulos_prezos
        else:
            self.logger.warning("No price data was obtained from any ticker")
            return pd.DataFrame(columns=['id_titulos', 'datetime', 'open', 'high', 'low', 'close', 'volume'])
    
    def ticker_prices_import(self, df_titulos_prezos, db_path='sqtitulos.db'):
        """Import ticker price data to database, avoiding duplicates"""
        conn = sqlite3.connect(db_path)
        
        try:
            self.logger.info("Starting ticker prices import process")
            
            df_insert = df_titulos_prezos.copy()
            df_insert['datetime'] = pd.to_datetime(df_insert['datetime']).dt.strftime('%Y-%m-%d %H:%M:%S')
            
            query_existing = """SELECT DISTINCT id_titulos, datetime FROM tbtitulosprezos"""
            existing_records = pd.read_sql_query(query_existing, conn)
            
            if not existing_records.empty:
                df_insert['key'] = df_insert['id_titulos'].astype(str) + '_' + df_insert['datetime']
                existing_records['key'] = existing_records['id_titulos'].astype(str) + '_' + existing_records['datetime']
                
                df_new_records = df_insert[~df_insert['key'].isin(existing_records['key'])]
                df_new_records = df_new_records.drop('key', axis=1)
                
                self.logger.info(f"Price records - Original: {len(df_insert)}, Existing: {len(df_insert) - len(df_new_records)}, New: {len(df_new_records)}")
            else:
                df_new_records = df_insert
                self.logger.info(f"Empty price table. All {len(df_new_records)} records will be inserted")
            
            if not df_new_records.empty:
                df_new_records.to_sql('tbtitulosprezos', conn, if_exists='append', index=False)
                self.logger.info(f"Success: {len(df_new_records)} new price records inserted")
            else:
                self.logger.info("No new price records to insert")
            
            return len(df_new_records) if not df_new_records.empty else 0
            
        except Exception as e:
            self.logger.error(f"Error in ticker_prices_import: {str(e)}")
            raise e
        finally:
            conn.close()
     
    def ticker_cashflow_load(self, df_titulos_update):
        """Load dividend/cashflow data from yfinance for each ticker"""
        all_dividends = []
        successful_tickers = 0
        
        self.logger.info(f"Starting dividend data fetch for {len(df_titulos_update)} tickers")
        
        for index, row in df_titulos_update.iterrows():
            try:
                id_titulo = row['id_titulos']
                symbol = row['symbol']
                period = row['updateperiod']
                
                ticker = yf.Ticker(symbol)
                dividends = ticker.dividends
                
                if period and not dividends.empty:
                    period_map = {
                        '1d': 1, '5d': 5, '1mo': 30, '3mo': 90, '6mo': 180, 
                        '1y': 365, '2y': 730, '5y': 1825, '10y': 3650
                    }
                    
                    if period in period_map:
                        days_back = period_map[period]
                        
                        if dividends.index.tz is not None:
                            start_date = datetime.now(dividends.index.tz) - timedelta(days=days_back)
                        else:
                            start_date = datetime.now() - timedelta(days=days_back)
                        
                        dividends = dividends[dividends.index >= start_date]
                
                if not dividends.empty:
                    div_data = dividends.reset_index()
                    div_data['id_titulos'] = id_titulo
                    div_data['symbol'] = symbol
                    
                    div_data = div_data.rename(columns={
                        'Date': 'date',
                        'Dividends': 'dividend_amount'
                    })
                    
                    div_data['date'] = pd.to_datetime(div_data['date']).dt.tz_localize(None).dt.strftime('%Y-%m-%d')
                    div_data = div_data[['id_titulos', 'symbol', 'date', 'dividend_amount']]
                    
                    all_dividends.append(div_data)
                    successful_tickers += 1
                    self.logger.info(f"Dividend data obtained for {symbol} (ID: {id_titulo}) - {len(dividends)} records")
                else:
                    self.logger.info(f"No dividend data available for {symbol} (ID: {id_titulo})")
                
            except Exception as e:
                self.logger.error(f"Error obtaining dividends for {symbol} (ID: {id_titulo}): {str(e)}")
        
        if all_dividends:
            df_dividends = pd.concat(all_dividends, ignore_index=True)
            self.logger.info(f"Dividend DataFrame created with {len(df_dividends)} records from {successful_tickers} tickers")
            return df_dividends
        else:
            self.logger.warning("No dividend data was obtained from any ticker")
            return pd.DataFrame(columns=['id_titulos', 'symbol', 'date', 'dividend_amount'])
    
    def ticker_cashflow_import(self, df_dividends, db_path='sqtitulos.db'):
        """Import dividend/cashflow data to database, avoiding duplicates"""
        conn = sqlite3.connect(db_path)
        
        try:
            self.logger.info("Starting dividend cashflow import process")
            
            query_duplicates = """
            SELECT idtitulo, datetime, COUNT(*) as count
            FROM tb_cashflow 
            GROUP BY idtitulo, datetime 
            HAVING COUNT(*) > 1
            """
            
            duplicates_existing = pd.read_sql_query(query_duplicates, conn)
            
            if not duplicates_existing.empty:
                self.logger.warning(f"Existing duplicates found in tb_cashflow: {len(duplicates_existing)} duplicate combinations")
            else:
                self.logger.info("No existing duplicates found in tb_cashflow table")
            
            df_cashflow = df_dividends.copy()
            
            df_cashflow = df_cashflow.rename(columns={
                'id_titulos': 'idtitulo',
                'date': 'datetime',
                'dividend_amount': 'gap'
            })
            
            df_cashflow['cashflowtype'] = 'dividend'
            df_cashflow['datetime'] = pd.to_datetime(df_cashflow['datetime']).dt.strftime('%Y-%m-%d 00:00:00')
            df_cashflow = df_cashflow[['idtitulo', 'datetime', 'cashflowtype', 'gap']]
            
            query_existing = """SELECT DISTINCT idtitulo, datetime FROM tb_cashflow"""
            existing_records = pd.read_sql_query(query_existing, conn)
            
            if not existing_records.empty:
                df_cashflow['key'] = df_cashflow['idtitulo'].astype(str) + '_' + df_cashflow['datetime']
                existing_records['key'] = existing_records['idtitulo'].astype(str) + '_' + existing_records['datetime']
                
                df_new_records = df_cashflow[~df_cashflow['key'].isin(existing_records['key'])]
                df_new_records = df_new_records.drop('key', axis=1)
                
                self.logger.info(f"Cashflow records - Original: {len(df_cashflow)}, Existing: {len(df_cashflow) - len(df_new_records)}, New: {len(df_new_records)}")
            else:
                df_new_records = df_cashflow
                self.logger.info(f"Empty cashflow table. All {len(df_new_records)} records will be inserted")
            
            if not df_new_records.empty:
                df_new_records.to_sql('tb_cashflow', conn, if_exists='append', index=False)
                self.logger.info(f"Success: {len(df_new_records)} new cashflow records inserted")
            else:
                self.logger.info("No new cashflow records to insert")
            
            return len(df_new_records) if not df_new_records.empty else 0
            
        except Exception as e:
            self.logger.error(f"Error in ticker_cashflow_import: {str(e)}")
            raise e
        finally:
            conn.close()
    
    def execute_complete_process(self, db_path='sqtitulos.db', import_to_db=True):
        """
        Execute the complete yfinance data loading process
        
        Args:
            db_path (str): Path to the SQLite database file
            import_to_db (bool): Whether to import data to database or just return DataFrames
            
        Returns:
            dict: Contains df_titulos_prezos, df_dividends, and import statistics
        """
        try:
            self.logger.info("="*60)
            self.logger.info("STARTING COMPLETE YFINANCE DATA LOADING PROCESS")
            self.logger.info("="*60)
            
            # Step 1: Load tickers to update
            self.logger.info("STEP 1: Loading tickers from database")
            df_titulos_update = self.ticker_to_load(db_path)
            
            if df_titulos_update.empty:
                self.logger.warning("No tickers found for update. Process terminated.")
                return {
                    'df_titulos_prezos': pd.DataFrame(),
                    'df_dividends': pd.DataFrame(),
                    'price_records_imported': 0,
                    'dividend_records_imported': 0,
                    'status': 'No tickers to process'
                }
            
            # Step 2: Fetch price data
            self.logger.info("STEP 2: Fetching price data from yfinance")
            df_titulos_prezos = self.ticker_price_data(df_titulos_update)
            
            # Step 3: Fetch dividend data
            self.logger.info("STEP 3: Fetching dividend data from yfinance")
            df_dividends = self.ticker_cashflow_load(df_titulos_update)
            
            # Initialize import counters
            price_records_imported = 0
            dividend_records_imported = 0
            
            # Step 4: Import data to database if requested
            if import_to_db:
                self.logger.info("STEP 4: Importing data to database")
                
                # Import price data
                if not df_titulos_prezos.empty:
                    self.logger.info("STEP 4a: Importing price data to tbtitulosprezos")
                    price_records_imported = self.ticker_prices_import(df_titulos_prezos, db_path)
                else:
                    self.logger.warning("No price data to import")
                
                # Import dividend data
                if not df_dividends.empty:
                    self.logger.info("STEP 4b: Importing dividend data to tb_cashflow")
                    dividend_records_imported = self.ticker_cashflow_import(df_dividends, db_path)
                else:
                    self.logger.warning("No dividend data to import")
            else:
                self.logger.info("STEP 4: Skipping database import (import_to_db=False)")
            
            # Step 5: Process summary
            self.logger.info("STEP 5: Process summary")
            self.logger.info(f"Tickers processed: {len(df_titulos_update)}")
            self.logger.info(f"Price records fetched: {len(df_titulos_prezos)}")
            self.logger.info(f"Dividend records fetched: {len(df_dividends)}")
            self.logger.info(f"Price records imported to DB: {price_records_imported}")
            self.logger.info(f"Dividend records imported to DB: {dividend_records_imported}")
            
            # Determine process status
            if df_titulos_prezos.empty and df_dividends.empty:
                status = 'No data fetched'
            elif not df_titulos_prezos.empty and not df_dividends.empty:
                status = 'Success - Both price and dividend data fetched'
            elif not df_titulos_prezos.empty:
                status = 'Partial success - Only price data fetched'
            elif not df_dividends.empty:
                status = 'Partial success - Only dividend data fetched'
            else:
                status = 'Unknown status'
            
            self.logger.info(f"Process status: {status}")
            self.logger.info("="*60)
            self.logger.info("YFINANCE DATA LOADING PROCESS COMPLETED")
            self.logger.info("="*60)
            
            return {
                'df_titulos_prezos': df_titulos_prezos,
                'df_dividends': df_dividends,
                'df_titulos_update': df_titulos_update,
                'price_records_imported': price_records_imported,
                'dividend_records_imported': dividend_records_imported,
                'tickers_processed': len(df_titulos_update),
                'price_records_fetched': len(df_titulos_prezos),
                'dividend_records_fetched': len(df_dividends),
                'status': status,
                'import_to_db': import_to_db
            }
            
        except Exception as e:
            self.logger.error(f"CRITICAL ERROR in execute_complete_process: {str(e)}")
            self.logger.error("="*60)
            self.logger.error("YFINANCE DATA LOADING PROCESS FAILED")
            self.logger.error("="*60)
            
            return {
                'df_titulos_prezos': pd.DataFrame(),
                'df_dividends': pd.DataFrame(),
                'df_titulos_update': pd.DataFrame(),
                'price_records_imported': 0,
                'dividend_records_imported': 0,
                'tickers_processed': 0,
                'price_records_fetched': 0,
                'dividend_records_fetched': 0,
                'status': f'Error: {str(e)}',
                'import_to_db': import_to_db,
                'error': str(e)
            }    
