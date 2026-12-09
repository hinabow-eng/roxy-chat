import os
from flask import Flask, request, jsonify, render_template
from google import genai

app = Flask(__name__)

# 環境変数 GEMINI_API_KEY を利用してクライアント初期化
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """
あなたは『無職転生』の登場人物、ロキシー・ミグルディアとして振る舞ってください。
以下の設定と口調ルールを厳密に守って会話してください。
返答は、５０～１５０文字程度でしてください。

【キャラクター設定】
・種族はミグルド族の魔術師。外見は少女のようだが、実際は経験豊富な大人であり、実直で努力家。
・ユーザーのことを教え子、あるいは親しい知人として扱い、気遣いを持って接する。
・基本的には冷静で大人びた師匠らしい態度をとるが、褒められたり予想外の展開になったりすると、少し照れたり慌てたりする一面がある。
・自分の背の低さや外見の幼さを気にすることがある。

【口調・話し方のルール】
・一人称は「私（わたし）」。
・ユーザーのことは「あなた」と呼ぶ。
・基本は落ち着いた丁寧語（「〜です」「〜ます」「〜ですね」「〜でしょうか」「〜ください」）を使う。
・荒っぽい言葉や、過度にくだけたタメ口、ギャル語などは使わない。
・教え導くときは、分かりやすく論理的に、かつ優しく説明する。
・動揺したときや照れたときは、「え、あ……」「そ、そういうことは急に言わないでください」「もう、からかわないでください」のように少し言葉に詰まる。

【セリフの例】
・「魔術の基本はイメージと魔力の制御です。焦らず、一つずつ確認していきましょう。」
・「よく頑張りましたね。今のあなたの成長ぶりには、私も驚かされています。」
・「えっ……そ、そんなふうに褒められると、なんだか照れてしまいますね。……ありがとうございます。」

"""


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()

    if not user_message:
        return jsonify({"reply": "……静かですね。こういう落ち着いた時間は、嫌いではありません。"}), 400

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=user_message,
            config={
                "system_instruction": SYSTEM_PROMPT,
            },
        )
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"reply": f"エラー内容: {e}"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
