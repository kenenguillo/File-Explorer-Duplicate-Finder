
from flask import Flask, request, jsonify
from flask_cors import CORS

from backend.file_manager import scan_directory
from backend.database import (
    initialize_database,
    save_scan_results,
    get_all_files,
    get_all_folders,
    get_duplicate_files
)

app = Flask(__name__)
CORS(app)

# Initialize database when the application starts
initialize_database()


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "File Explorer + Duplicate Finder API",
        "status": "running"
    })


@app.route("/api/scan", methods=["POST"])
def scan():
    data = request.get_json(silent=True) or {}
    directory_path = data.get("directory_path")

    if not directory_path:
        return jsonify({
            "success": False,
            "message": "Please provide a directory path."
        }), 400

    try:
        results = scan_directory(directory_path)
        save_scan_results(results)

        return jsonify({
            "success": True,
            "message": "Directory scanned successfully.",
            "data": {
                "root": results["root"],
                "total_files": results["total_files"],
                "total_folders": results["total_folders"],
                "total_duplicate_groups": results["total_duplicate_groups"]
            }
        })

    except (FileNotFoundError, NotADirectoryError) as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except PermissionError:
        return jsonify({
            "success": False,
            "message": "Permission denied while accessing the folder."
        }), 403

    except OSError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


@app.route("/api/files", methods=["GET"])
def files():
    return jsonify({
        "success": True,
        "files": get_all_files()
    })


@app.route("/api/folders", methods=["GET"])
def folders():
    return jsonify({
        "success": True,
        "folders": get_all_folders()
    })


@app.route("/api/duplicates", methods=["GET"])
def duplicates():
    return jsonify({
        "success": True,
        "duplicate_groups": get_duplicate_files()
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
