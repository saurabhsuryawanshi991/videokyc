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
            'server': os.getenv('DLP2_HOST', '192.168.0.180\mssqlserver2019'),
            'user': os.getenv('DLP2_USER', 'dlp'),
            'password': os.getenv('DLP2_PASSWORD', 'Secure#9922$'),
            'database': os.getenv('DLP2_NAME', 'gold_8_dlp2'),
        }
    
    # Extract hostname from origin
    try:
        from urllib.parse import urlparse
        parsed = urlparse(origin)
        hostname = parsed.hostname or parsed.path
        print(parsed.hostname, 'the parsed hostname for the dlp2 connection')
    except Exception:
        hostname = origin

    # LOCAL + UAT (myuat.crmnextlab.com or localhost)
    if 'myuat.crmnextlab.com' in hostname or hostname == 'localhost':
        return {
            'server': os.getenv('DLP2_HOST', '192.168.0.180\mssqlserver2019'),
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
        
        print(db_config['server'], db_config['user'], db_config['database'], db_config['password'], 'the db config for the dlp2 connection' )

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
            print('searching by mobile number is valid and quinox')
            query = """
                SELECT
                    ApplicationId,
                    FirstName,
                    LastName,
                    Email,
                    Phone
                FROM Application
                WHERE Phone LIKE ?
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
                    Phone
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
                'mobile': row.Phone or ''
            })
        
        cursor.close()
        conn.close()
        
        logger.info(f"DLP2 search for '{search_query}' returned {len(results)} results")
        
        return results
        
    except ImportError:
        logger.error("pyodbc not installed")
        return []
    except Exception as e:
        logger.error(f"DLP2 database error: {str(e)}")
        return []


def fetch_customers_by_assignto(
    assignto_ids: list,
    origin: Optional[str] = None,
) -> list:
    """
    Fetch customers from DLP2 application table filtered by assigntoid.
    Only returns rows where both email and mobile are not null.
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

        # Ensure single ID handling (since you expect only one)
        if not assignto_ids:
            logger.warning("Empty assignto_ids received")
            return []

        assignto_id = assignto_ids[0]

        print(assignto_ids, assignto_id, "assignto_id used for query")

        query = """
            SELECT
                ApplicationId,
                FirstName,
                LastName,
                Email,
                Mobile
            FROM application
            WHERE assigntoid = ?
              AND email IS NOT NULL
        """

        cursor.execute(query, (assignto_id,))

        print(query, "this is the query executed")

        results = []
        for row in cursor.fetchall():
            results.append({
                'application_id': row.ApplicationId,
                'first_name': row.FirstName or '',
                'last_name': row.LastName or '',
                'email': row.Email or '',
                'mobile': row.Mobile or '',
            })

        cursor.close()
        conn.close()

        logger.info(f"DLP2 assignto fetch returned {len(results)} results")
        return results

    except ImportError:
        logger.error("pyodbc not installed")
        return []

    except Exception as e:
        logger.error(f"DLP2 fetch_customers_by_assignto error: {str(e)}")
        return []


def get_user_id_from_az_user(login_id: str, origin: Optional[str] = None) -> Optional[int]:
    """
    Get UserID from az_user table where LoginID = <login_id>.
    
    Args:
        login_id: The login ID (email) to search for
        origin: The origin URL for database selection
        
    Returns:
        UserID as integer if found, None otherwise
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
        
        # Query az_user table for UserID where LoginID = ?
        query = """
            SELECT UserID
            FROM az_user
            WHERE LoginID = ?
        """
        
        cursor.execute(query, (login_id,))
        row = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if row:
            user_id = row.UserID
            logger.info(f"Found UserID {user_id} for LoginID {login_id}")
            return user_id
        else:
            logger.warning(f"No UserID found for LoginID {login_id}")
            return None
            
    except ImportError:
        logger.error("pyodbc not installed")
        return None
    except Exception as e:
        logger.error(f"DLP2 database error in get_user_id_from_az_user: {str(e)}")
        return None