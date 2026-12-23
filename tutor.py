"""Offline study-prompt builder; no model API is called."""
import argparse
LEVELS = {"beginner": "입문", "intermediate": "중급", "advanced": "심화"}

def build_prompt(topic, question, level="beginner"):
    topic, question = topic.strip(), question.strip()
    if not topic or not question: raise ValueError("주제와 질문을 입력해 주세요.")
    if level not in LEVELS: raise ValueError("지원하지 않는 수준입니다.")
    return f"수준: {LEVELS[level]}\n주제: {topic}\n질문: {question}\n핵심 개념과 예시를 설명하고 확인 질문 하나를 제시해 주세요."

def main():
    parser = argparse.ArgumentParser(description="오프라인 AI 튜터 프롬프트 생성")
    parser.add_argument("--topic", required=True, help="학습 주제")
    parser.add_argument("--question", required=True, help="학습 질문")
    parser.add_argument("--level", choices=LEVELS, default="beginner")
    args = parser.parse_args()
    try:
        print(build_prompt(args.topic, args.question, args.level))
    except ValueError as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()
