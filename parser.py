from collections import Counter, defaultdict
from datetime import datetime
import json
import re

# ================= НАСТРОЙКИ =================
INPUT_FILE = 'result.json'
OUTPUT_FILE = 'stats.json'
TARGET_YEAR = 2026
SPECIAL_WORDS = ['люблю', 'скучаю', 'целую', 'кушать', 'спать', 'доброе утро']
STOP_WORDS = {
    'и',
    'в',
    'не',
    'что',
    'он',
    'на',
    'я',
    'с',
    'как',
    'а',
    'то',
    'все',
    'она',
    'так',
    'его',
    'но',
    'да',
    'ты',
    'к',
    'у',
    'же',
    'вы',
    'за',
    'бы',
    'по',
    'только',
    'ее',
    'мне',
    'было',
    'вот',
    'от',
    'меня',
    'еще',
    'нет',
    'о',
    'из',
}
# =============================================


def extract_text(text_field):
  if isinstance(text_field, str):
    return text_field
  if isinstance(text_field, list):
    return ''.join(
        item if isinstance(item, str) else item.get('text', '')
        for item in text_field
        if isinstance(item, (str, dict))
    )
  return ''


def parse_chat():
  print(f'Читаю файл {INPUT_FILE}...')
  with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)

  messages = data.get('messages', [])
  total_messages = total_words = total_chars = 0
  by_author, words_by_author = Counter(), Counter()
  word_counter, special_counter, emoji_counter = Counter(), Counter(), Counter()
  days_counter, hours_counter, months_counter = Counter(), Counter(), Counter()
  longest_msg = {'text': '', 'length': 0, 'author': '', 'date': ''}

  emoji_pattern = re.compile(
      '[\U0001f600-\U0001f64f\U0001f300-\U0001f5ff\U0001f680-\U0001f6ff\U0001f1e0-\U0001f1ff\U00002702-\U000027b0\U0001f900-\U0001f9ff\U00002600-\U000026ff]+',
      flags=re.UNICODE,
  )

  for msg in messages:
    date_str = msg.get('date')
    if msg.get('type') != 'message' or not date_str:
      continue

    dt = datetime.fromisoformat(date_str)
    if dt.year != TARGET_YEAR:
      continue

    author = msg.get('from', 'Неизвестно')
    text = extract_text(msg.get('text', ''))

    total_messages += 1
    by_author[author] += 1
    days_counter[dt.strftime('%Y-%m-%d')] += 1
    hours_counter[dt.hour] += 1
    months_counter[dt.month] += 1

    if text:
      clean_text = text.strip()
      length = len(clean_text)
      total_chars += length

      if length > longest_msg['length']:
        longest_msg = {
            'text': (
                clean_text[:200] + '...' if length > 200 else clean_text
            ),
            'length': length,
            'author': author,
            'date': dt.strftime('%d.%m.%Y'),
        }

      for em_group in emoji_pattern.findall(clean_text):
        for char in em_group:
          emoji_counter[char] += 1

      lower_text = clean_text.lower()
      for sp in SPECIAL_WORDS:
        if sp in lower_text:
          special_counter[sp] += lower_text.count(sp)

      words = re.findall(r'[а-яёa-z]+', lower_text)
      total_words += len(words)
      words_by_author[author] += len(words)

      for w in words:
        if len(w) > 2 and w not in STOP_WORDS:
          word_counter[w] += 1

  most_active_day = days_counter.most_common(1)[0] if days_counter else ('-', 0)
  most_active_hour = (
      hours_counter.most_common(1)[0] if hours_counter else (0, 0)
  )

  stats = {
      'year': TARGET_YEAR,
      'total_messages': total_messages,
      'total_words': total_words,
      'total_chars': total_chars,
      'authors': {
          author: {
              'messages': count,
              'percentage': (
                  round((count / total_messages) * 100, 1)
                  if total_messages
                  else 0
              ),
              'words': words_by_author[author],
          }
          for author, count in by_author.items()
      },
      'top_words': dict(word_counter.most_common(15)),
      'special_words': dict(special_counter),
      'top_emojis': dict(emoji_counter.most_common(10)),
      'records': {
          'most_active_day': {
              'date': most_active_day[0],
              'count': most_active_day[1],
          },
          'most_active_hour': {
              'hour': f'{most_active_hour[0]:02d}:00',
              'count': most_active_hour[1],
          },
          'longest_message': longest_msg,
      },
      'activity_by_hour': {
          f'{h:02d}:00': hours_counter[h] for h in range(24)
      },
      'activity_by_month': dict(sorted(months_counter.items())),
  }

  with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)

  print(f'Готово! Обработано сообщений за {TARGET_YEAR} год: {total_messages}')
  print(f'Результат сохранен в файл {OUTPUT_FILE}')


if __name__ == '__main__':
  parse_chat()
