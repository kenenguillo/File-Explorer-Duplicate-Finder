
import os

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from backend.file_manager import scan_directory
from backend.database import (
    initialize_database,
    save_scan_results,
    get_all_files,
    get_all_folders,
    get_duplicate_files
)

# Project paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_FOLDER = os.path.join(BASE_DIR, "frontend")

app = Flask(__name__)
CORS(app)

# Store the latest folder tree in memory
latest_tree = None
latest_tree_nodes = 0

# Initialize database
initialize_database()


# ==========================================
# FRONTEND ROUTES
# ==========================================

@app.route("/")
def home():
    return send_from_directory(FRONTEND_FOLDER, "index.html")


@app.route("/js/<path:filename>")
def javascript_files(filename):
    return send_from_directory(
        os.path.join(FRONTEND_FOLDER, "js"),
        filename
    )


@app.route("/css/<path:filename>")
def css_files(filename):
    return send_from_directory(
        os.path.join(FRONTEND_FOLDER, "css"),
        filename
    )


# ==========================================
# API ROUTES
# ==========================================

@app.route("/api/scan", methods=["POST"])
def scan():
    global latest_tree, latest_tree_nodes

    data = request.get_json(silent=True) or {}
    directory_path = data.get("directory_path")

    if not directory_path:
        return jsonify({
            "success": False,
            "message": "Please provide a folder path."
        }), 400

    try:
        results = scan_directory(directory_path)
        save_scan_results(results)

        latest_tree = results["tree"]
        latest_tree_nodes = results["total_tree_nodes"]

        return jsonify({
            "success": True,
            "message": "Folder scanned successfully.",
            "root": results["root"],
            "total_files": results["total_files"],
            "total_folders": results["total_folders"],
            "total_duplicate_groups": results["total_duplicate_groups"],
            "total_tree_nodes": results["total_tree_nodes"]
        })

    except (FileNotFoundError, NotADirectoryError) as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except PermissionError:
        return jsonify({
            "success": False,
            "message": "Permission denied."
        }), 403

    except Exception as error:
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
    duplicate_groups = get_duplicate_files()

    return jsonify({
        "success": True,
        "duplicates": duplicate_groups
    })


@app.route("/api/tree", methods=["GET"])
def tree():
    if latest_tree is None:
        return jsonify({
            "success": False,
            "message": "No folder has been scanned yet."
        }), 404

    return jsonify({
        "success": True,
        "tree": latest_tree,
        "total_tree_nodes": latest_tree_nodes
    })


# ==========================================
# RUN SERVER
# ==========================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)
