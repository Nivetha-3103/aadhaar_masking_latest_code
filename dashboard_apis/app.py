from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import os
import urllib.parse

load_dotenv()

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_PORT = os.getenv("SQL_PORT")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = os.getenv("SQL_PASSWORD")

if SQL_USERNAME and SQL_PASSWORD:
    encoded_password = urllib.parse.quote_plus(SQL_PASSWORD)
    connection_string = (
        f"mssql+pytds://{SQL_USERNAME}:{encoded_password}@{SQL_SERVER}:{SQL_PORT}/{SQL_DATABASE}"
    )
else:
    connection_string = (
        f"mssql+pyodbc://@{SQL_SERVER}/{SQL_DATABASE}"
        "?driver=ODBC+Driver+17+for+SQL+Server&Trusted_Connection=yes"
    )

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

app.config["SQLALCHEMY_DATABASE_URI"] = connection_string
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
engine = create_engine(connection_string)


def run_stored_procedure(sp_name, params):
    with engine.connect() as conn:
        param_list = ', '.join([f"@{key} = :{key}" for key in params.keys()])
        sql = text(f"EXEC {sp_name} {param_list}")
        result = conn.execute(sql, params)
        rows = [dict(row) for row in result.mappings().all()]
        return rows


@app.route('/api/dashboard-details', methods=['GET'])
def dashboard_details():
    from_date = request.args.get('fromDate')
    to_date = request.args.get('toDate')
    filter_type = request.args.get('filterType', 'all')
    try:
        data = run_stored_procedure(
            'dbo.sp_get_dashboard_details',
            {'fromDate': from_date, 'toDate': to_date, 'filterType': filter_type}
        )
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/documents-details', methods=['GET'])
def documents_details():
    referenceTable = request.args.get('referenceTable', 'documents')
    filter_type = request.args.get('filterType', 'all')
    from_date = request.args.get('fromDate')
    to_date = request.args.get('toDate')
    try:
        data = run_stored_procedure(
            'dbo.sp_get_documents_details',
            {
                'refTable': referenceTable,
                'filterType': filter_type,
                'fromDate': from_date,
                'toDate': to_date
            }
        )
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/month-wise-details', methods=['GET'])
def month_wise_details():
    from_date = request.args.get('fromDate')
    to_date = request.args.get('toDate')
    filter_type = request.args.get('filterType', 'all')
    try:
        data = run_stored_procedure(
            'dbo.sp_get_month_wise_details',
            {'fromDate': from_date, 'toDate': to_date, 'filterType': filter_type}
        )
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5050)
