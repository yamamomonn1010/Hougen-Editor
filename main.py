import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

# 選択できる代表的な方言のリスト
DIALECTS = [
    "関西弁（大阪弁）",
    "博多弁",
    "津軽弁",
    "沖縄方言（うちなーぐち）",
    "土佐弁",
]

# 誇張レベル（1〜5）に応じたAIへの指示内容
LEVEL_DESCRIPTIONS = {
    1: "標準語をベースに、語尾や一部の言葉だけを軽く方言にする。",
    2: "自然な会話レベルで、方言の語彙や語尾をしっかり使う。",
    3: "濃いめの方言で、方言特有の言い回しや感嘆詞を積極的に混ぜる。",
    4: "かなり誇張された方言で、方言の語彙や語尾を大幅に強調する。",
    5: "言葉遊びとしてコミカルなほど極端に、語彙・語尾・言い回しを限界まで誇張する。",
}


def get_input_text():
    """変換したい日本語の文章を入力させる"""
    while True:
        text = input("\n変換したい日本語の文章を入力してください:\n> ").strip()
        if text:
            return text
        print("エラー: 文章が空です。1文字以上入力してください。")


def select_dialect():
    """変換先の方言を選択、または自由入力させる"""
    print("\n変換先の方言を選んでください:")
    for i, name in enumerate(DIALECTS, start=1):
        print(f"  {i}. {name}")
    free_choice_num = len(DIALECTS) + 1
    print(f"  {free_choice_num}. その他（自由に入力する）")

    while True:
        choice = input(f"番号を入力 (1〜{free_choice_num}): ").strip()
        if choice.isdigit():
            num = int(choice)
            if 1 <= num <= len(DIALECTS):
                return DIALECTS[num - 1]
            if num == free_choice_num:
                # 選択肢にない方言を自由入力させる
                while True:
                    custom = input("方言名を入力してください（例: 名古屋弁、広島弁）: ").strip()
                    if custom:
                        return custom
                    print("エラー: 方言名が空です。入力してください。")
        print(f"エラー: 1〜{free_choice_num}の数字を入力してください。")


def select_level():
    """誇張レベルを1〜5で指定させる"""
    print("\n誇張レベルを指定してください（1: ほんのり 〜 5: コミカルなほど極端）")
    while True:
        level_str = input("レベルを入力 (1〜5): ").strip()
        if level_str.isdigit():
            level = int(level_str)
            if 1 <= level <= 5:
                return level
        print("エラー: 1〜5の半角数字を入力してください。")


def convert_to_dialect(client, model_name, text, dialect, level):
    """Gemini APIを呼び出して文章を方言に変換する"""
    # AIの振る舞いと変換ルールをシステム指示として設定
    system_instruction = (
        "あなたは日本語の方言変換エディターです。"
        "入力された文章を、指定された方言と誇張レベルに従って変換してください。\n"
        "【変換ルール】\n"
        "- 元の文章の意味を正確に維持すること。\n"
        "- 方言特有の語彙や語尾を積極的に使用すること。\n"
        "- 誇張レベル5では、言葉遊びとしてコミカルなほど極端な表現にすること。\n"
        "- 元の文章にない事実を追加しないこと。\n"
        "- 地域や住民を侮辱・差別する表現は避けること。\n"
        "- 解説や挨拶は一切含めず、変換結果の文章のみを返すこと。"
    )

    # 変換対象と条件をプロンプトとして作成
    user_prompt = (
        f"変換先の方言: {dialect}\n"
        f"誇張レベル: {level} / 5（{LEVEL_DESCRIPTIONS[level]}）\n"
        f"変換したい文章:\n{text}"
    )

    try:
        # Gemini APIへリクエストを送信
        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
            ),
        )
        if not response.text:
            print("エラー: APIから変換結果を取得できませんでした。")
            return None
        return response.text.strip()

    except errors.APIError as e:
        # APIキー不正、モデル名エラー、利用制限などのAPIエラーを捕捉
        print(f"APIエラーが発生しました (コード: {e.code}): {e.message}")
        return None
    except Exception as e:
        # 通信エラーなどその他の予期せぬエラーを捕捉
        print(f"エラーが発生しました: {e}")
        return None


def main():
    # .envファイルから環境変数を読み込む
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("GEMINI_MODEL")

    # 環境変数が設定されているか確認（未設定や初期値のままなら終了）
    if not api_key or api_key == "your_gemini_api_key_here":
        print("エラー: .envファイルに有効な GEMINI_API_KEY が設定されていません。")
        sys.exit(1)
    if not model_name:
        print("エラー: .envファイルに GEMINI_MODEL が設定されていません。")
        sys.exit(1)

    # Gemini APIクライアントを初期化
    client = genai.Client(api_key=api_key)

    print("=== 誇張方言変換エディター ===")
    print("入力した日本語を、指定した方言に誇張して変換します。")

    # ユーザーが終了を選ぶまで繰り返し実行
    while True:
        text = get_input_text()
        dialect = select_dialect()
        level = select_level()

        print("\n変換中...")
        result = convert_to_dialect(client, model_name, text, dialect, level)

        if result:
            print("\n--- 変換結果 ---")
            print(result)
            print("----------------")

        # 続けるかどうかを確認
        while True:
            again = input("\n続けて別の文章を変換しますか？ (y/n): ").strip().lower()
            if again in ("y", "yes"):
                break
            if again in ("n", "no"):
                print("エディターを終了します。ご利用ありがとうございました！")
                return
            print("エラー: y または n を入力してください。")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # Ctrl+Cで中断された場合に安全に終了する
        print("\n処理を中断して終了します。")