"""
Database utility for DLP2 external database connections.
Selects database config based on request origin/host.
"""
import os
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


def select_db_config(origin: Optional[str] = None) -> Dict[str, str]:
    """
    Select database configuration based on the origin/host.
    
    Args:
        origin: The origin URL (e.g., from request headers)
        
    Returns:
        Dictionary with database connection details
    """
    if not origin:
        # Fallback to DLP2 (LOCAL) configuration
        return {
            'server': os.getenv('DLP2_HOST', '192.168.0.180\\mssqlserver2019'),
            'user': os.getenv('DLP2_USER', 'dlp'),
            'password': os.getenv('DLP2_PASSWORD', 'Secure#9922$'),
            'database': os.getenv('DLP2_NAME', 'gold_8_dlp2'),
        }
    
    # Extract hostname from origin
    try:
        from urllib.parse import urlparse
        parsed = urlparse(origin)
        hostname = parsed.hostname or parsed.path
    except Exception:
        hostname = origin

    # LOCAL + UAT (myuat.crmnextlab.com or localhost)
    if 'myuat.crmnextlab.com' in hostname or hostname == 'localhost':
        return {
            'server': os.getenv('DLP2_HOST', '192.168.0.180\\mssqlserver2019'),
            'user': os.getenv('DLP2_USER', 'dlp'),
            'password': os.getenv('DLP2_PASSWORD', 'Secure#9922$'),
            'database': os.getenv('DLP2_NAME', 'gold_8_dlp2'),
        }
    
    # PROD (dlp.businessbywire.com)
    if 'dlp.businessbywire.com' in hostname:
        return {
            'server': os.getenv('GCP_PROD_HOST', '10.76.0.3'),
            'user': os.getenv('GCP_PROD_USER', 'PIC@jyoti.mankar'),
            'password': os.getenv('GCP_PROD_PASSWORD', 'WzSd06lNITXtEmiy'),
            'database': os.getenv('GCP_PROD_NAME', 'GOLD_8_DLP2_17_Nov_2025'),
        }
    
    # RHB (picdemo.businessbywire.com)
    if 'picdemo.businessbywire.com' in hostname:
        return {
            'server': os.getenv('GCP_RHB_HOST', '10.76.0.3'),
            'user': os.getenv('GCP_RHB_USER', 'PIC@jyoti.mankar'),
            'password': os.getenv('GCP_RHB_PASSWORD', 'WzSd06lNITXtEmiy'),
            'database': os.getenv('GCP_RHB_NAME', 'BN_PS_DLP2_V2_04122025'),
        }
    
    # Default to DLP2 (LOCAL)
    logger.warning(f"Unknown domain: {hostname}, falling back to DLP2 config")
    return {
        'server': os.getenv('DLP2_HOST', '192.168.0.180\\mssqlserver2019'),
        'user': os.getenv('DLP2_USER', 'dlp'),
        'password': os.getenv('DLP2_PASSWORD', 'Secure#9922$'),
        'database': os.getenv('DLP2_NAME', 'gold_8_dlp2'),
    }


def search_customers_from_dlp2(
    search_query: str,
    origin: Optional[str] = None,
    search_type: str = 'email'
) -> list:
    """
    Search customers in DLP2 database by mobile or email based on search_type.
    
    Args:
        search_query: The search string
        origin: The origin URL for database selection
        search_type: 'mobile' or 'email'
        
    Returns:
        List of customer records matching the search
    """
    try:
        import pyodbc
        
        db_config = select_db_config(origin)
        
        connection_string = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={db_config['server']};"
            f"UID={db_config['user']};"
            f"PWD={db_config['password']};"
            f"DATABASE={db_config['database']};"
        )
        
        conn = pyodbc.connect(connection_string, timeout=30)
        cursor = conn.cursor()
        
        # Build query based on search type
        if search_type == 'mobile':
            query = """
                SELECT *
                    ApplicationId,
                    FirstName,
                    LastName,
                    Email,
                    Mobile
                FROM Application
                WHERE Mobile LIKE ?
            """
            search_pattern = f"{search_query}%"
            cursor.execute(query, (search_pattern,))
        else:  # email
            query = """
                SELECT
                    ApplicationId,
                    FirstName,
                    LastName,
                    Email,
                    Mobile
                FROM Application
                WHERE Email LIKE ?
            """
            search_pattern = f"{search_query}%"
            cursor.execute(query, (search_pattern,))
        
        print("Query:", query)
        print("Params:", search_pattern)

        results = []
        for row in cursor.fetchall():
            results.append({
                'application_id': row.ApplicationId,
                'first_name': row.FirstName or '',
                'last_name': row.LastName or '',
                'email': row.Email or '',
                'mobile': row.Mobile or ''
            })
        
        cursor.close()
        conn.close()
        
        logger.info(f"DLP2 search for '{search_query}' returned {len(results)} results")
        
        print(results, 'results for the return of the data clash mahshsh')
        
        return results
        
    except ImportError:
        logger.error("pyodbc not installed")
        return []
    except Exception as e:
        logger.error(f"DLP2 database error: {str(e)}")
        return []