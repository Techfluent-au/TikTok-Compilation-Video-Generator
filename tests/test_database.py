import sys
import os
from unittest.mock import MagicMock, patch

# Add the 'TikTok Server' directory to the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'TikTok Server')))

import database

@patch('database.get_cursor')
def test_geClipsByStatusWithoutIds_sql_injection(mock_get_cursor):
    """
    Tests that the geClipsByStatusWithoutIds function is not vulnerable to SQL injection.
    """
    # Arrange
    mock_cursor = MagicMock()
    mock_get_cursor.return_value.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = []

    filterName = "' OR '1'='1"
    status = "FOUND"
    limit = 10
    idlist = ["1", "2", "3"]

    # Act
    database.geClipsByStatusWithoutIds(filterName, status, limit, idlist)

    # Assert
    format_strings = ','.join(["%s"] * len(idlist))
    expected_query = f"SELECT clip_data FROM clip_bin WHERE filter_name = %s and status = %s and clip_id not in ({format_strings}) LIMIT {int(limit)};"
    expected_args = (filterName, status) + tuple(idlist)

    mock_cursor.execute.assert_any_call(expected_query, expected_args)
