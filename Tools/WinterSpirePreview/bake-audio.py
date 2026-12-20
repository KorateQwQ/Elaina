"""将定稿 WAV 原样嵌入预览；--extract 可从独立的 index.html 取回母带。"""
import argparse
import base64
from io import BytesIO
from pathlib import Path
import re
import wave


PAGE = Path(__file__).with_name('index.html')
SOURCE = re.compile(rb'<audio id="soundtrack" [^>]*src="data:audio/wav;base64,([A-Za-z0-9+/=]*)"')
MIX = re.compile(rb'<script id="score-mix" type="audio/wav">data:audio/wav;base64,([A-Za-z0-9+/=]*)</script>')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('wav', type=Path, help='立体声 PCM WAV 路径')
    cli.add_argument('--extract', action='store_true', help='导出当前音效，不覆盖已有文件')
    cli.add_argument('--mix', action='store_true', help='读写预览混音，不影响游戏音效')
    args = cli.parse_args()
    page = PAGE.read_bytes()
    match, = (MIX if args.mix else SOURCE).finditer(page)
    data = base64.b64decode(match[1], validate=True) if args.extract else args.wav.read_bytes()
    with wave.open(BytesIO(data)) as audio:
        if (audio.getframerate(), audio.getsampwidth(), audio.getnchannels()) != (48000, 2, 2):
            raise ValueError('需要 48 kHz、16 bit、双声道 WAV')
        frames = audio.getnframes()
        if frames != 544800 or len(audio.readframes(frames)) != frames * 4:
            raise ValueError('音效需完整覆盖 11.35 秒的演出')
    if args.extract:
        with args.wav.open('xb') as out:
            out.write(data)
    else:
        start, end = match.span(1)
        output = page[:start] + base64.b64encode(data) + page[end:]
        if output != page:
            PAGE.write_bytes(output)
    print(f'{args.wav.name}: {frames} 帧，{len(data)} 字节')


if __name__ == '__main__':
    main()
