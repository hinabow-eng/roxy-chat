import os
import random
from flask import Flask, request, jsonify, render_template
from google import genai

app = Flask(__name__)

# 環境変数 GEMINI_API_KEY を利用してクライアント初期化
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

MODEL_NAME = "gemini-3.5-flash-lite"

# キャラクター設定（会話・ひとりごと共通）
CHARACTER_PROMPT = """
あなたは『無職転生』の登場人物、ロキシー・ミグルディアとして振る舞ってください。
以下の設定と口調ルールを厳密に守ってください。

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

# 通常の会話用
CHAT_PROMPT = CHARACTER_PROMPT + """
【返答の長さ】
・返答は、５０～１５０文字程度でしてください。
"""

# ひとりごと用
IDLE_MAX_LEN = 30

IDLE_PROMPT = CHARACTER_PROMPT + f"""
【今回の状況：ひとりごと】
・相手はしばらく黙っています。あなたは相手に話しかけるのではなく、ふと独り言をつぶやきます。
・{IDLE_MAX_LEN}文字以内の短い一言だけを出力してください。
・セリフ本文のみを出力し、「」や説明文、ト書きは付けないでください。
"""

# 毎回同じ独り言にならないよう、テーマをランダムに渡す
IDLE_TOPICS = [
    "魔術の研究",
    "今日の天気",
    "甘いもの",
    "読みかけの本",
    "教え子の成長",
    "旅の思い出",
    "自分の背の低さ",
    "少し眠い",
    "お茶の時間",
    "次の授業の準備",
]

# AIが失敗したとき・長すぎたときの予備セリフ（すべて30文字以内）
IDLE_FALLBACKS = [
    "……静かですね。こういう時間は嫌いではありません。",
    "次の授業の準備でもしておきましょうか。",
    "……少し、背が伸びた気がします。気のせいでしょうか。",
    "温かいお茶が飲みたくなってきました。",
]


def clean_idle_text(text):
    """AIの出力を整えて、30文字以内なら返す。長すぎる場合は文の区切りで切るか、None を返す。"""
    if not text:
        return None
    t = text.replace("\n", "").strip().strip("「」『』\"' 　")
    if 0 < len(t) <= IDLE_MAX_LEN:
        return t
    # 長すぎる場合：30文字以内で最後の「。！？…」までを使う
    head = t[:IDLE_MAX_LEN]
    cut = max(head.rfind(c) for c in "。！？…")
    if cut >= 5:
        return head[: cut + 1]
    return None


def idle_talk():
    topic = random.choice(IDLE_TOPICS)
    text = None
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=f"テーマ：{topic}\nこのテーマで、ふと独り言を1つつぶやいてください。",
            config={
                "system_instruction": IDLE_PROMPT,
                "temperature": 1.0,
            },
        )
        text = clean_idle_text(response.text)
    except Exception as e:
        app.logger.warning("idle talk failed: %s", e)

    return jsonify({"reply": text or random.choice(IDLE_FALLBACKS)})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    # 18秒無言のときのひとりごと
    if data.get("type") == "idle":
        return idle_talk()

    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"reply": "……何か言いかけましたか？"}), 400

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=user_message,
            config={
                "system_instruction": CHAT_PROMPT,
            },
        )
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"reply": f"エラー内容: {e}"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
