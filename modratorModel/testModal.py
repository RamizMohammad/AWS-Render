from flask import Flask, request, jsonify
from modrate import ONNXHinglishModerator

app = Flask(__name__)
moderator = ONNXHinglishModerator("hinglish_moderator.onnx")

@app.route('/')
def home():
    return jsonify({"message": "Hinglish Moderator Flask API running"})

@app.route('/check-post', methods=['POST'])
def check_post():
    data = request.get_json()
    if not data or 'content' not in data:
        return jsonify({"error": "Missing 'content' field"}), 400

    content = data['content']
    flagged = moderator.is_offensive(content)
    return jsonify({"flagged": flagged})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
