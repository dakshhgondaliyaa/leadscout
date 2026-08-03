import gspread
from google.oauth2.service_account import Credentials
import logging

logger = logging.getLogger(__name__)

SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

def write_to_sheet(rows, sheet_name_or_id, service_account_file, share_email=None):
    """
    Writes data to a Google Sheet. Creates it if it doesn't exist.
    """
    if not rows:
        logger.info("No data to write to Sheets.")
        return

    try:
        credentials = Credentials.from_service_account_file(
            service_account_file, scopes=SCOPES
        )
        gc = gspread.authorize(credentials)
    except Exception as e:
        logger.error(f"Failed to authenticate with Google Sheets: {e}")
        return

    # Try to open existing or create new
    try:
        sh = gc.open(sheet_name_or_id)
        logger.info(f"Opened existing spreadsheet: {sheet_name_or_id}")
    except gspread.exceptions.SpreadsheetNotFound:
        try:
            sh = gc.create(sheet_name_or_id)
            logger.info(f"Created new spreadsheet: {sheet_name_or_id}")
            if share_email:
                sh.share(share_email, perm_type='user', role='writer')
                logger.info(f"Shared spreadsheet with: {share_email}")
        except Exception as e:
            logger.error(f"Failed to create spreadsheet: {e}")
            return
            
    try:
        worksheet = sh.sheet1
        
        # Headers
        headers = list(rows[0].keys())
        # Capitalize headers to match CSV
        headers_display = [h.capitalize() for h in headers]
        
        # Format rows as lists
        data = []
        for row in rows:
            data.append([str(row.get(h, "")) for h in headers])
            
        # Write headers if empty
        if not worksheet.get_all_values():
            worksheet.append_row(headers_display)
            
        # Append data
        if data:
            worksheet.append_rows(data)
            logger.info(f"Appended {len(data)} rows to {sheet_name_or_id}")
            
    except Exception as e:
        logger.error(f"Failed to write to worksheet: {e}")
