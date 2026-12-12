"""PDF 에서 글 꺼내기 — PDF 에는 '문단'이 없다. 좌표에 찍힌 글자 조각만 있다.

작은 PDF 를 코드로 직접 만들어(2단 편집 + 머리글·바닥글 + 스캔 쪽) pypdf 로 읽어 본다.
어떤 문제가 생기는지 보고, 좌표를 이용해 고친다.

※ 한글 글꼴을 파일에 심지 않고 만들 수 있도록 예제 PDF 의 본문은 영어다. 한국어 PDF 에서도 문제는 같다.
"""

import io
from collections import Counter

from pypdf import PdfReader


def make_pdf(pages: list[list[tuple[int, int, str]]]) -> bytes:
    """쪽마다 (x, y, 글) 목록을 받아 그 좌표에 글을 찍은 PDF 를 만든다. PDF 가 글을 저장하는 방식 그대로다."""
    objs: list[bytes] = [b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    pages_id = 2 + 2 * len(pages)
    kids = []
    for items in pages:
        stream = b"BT /F1 10 Tf\n" + b"".join(f"1 0 0 1 {x} {y} Tm ({t}) Tj\n".encode("latin-1") for x, y, t in items) + b"ET"
        objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        res = "/Resources << /Font << /F1 1 0 R >> >>"
        objs.append(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 595 842] /Contents {len(objs)} 0 R {res} >>".encode())
        kids.append(len(objs))
    objs.append(f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode())
    objs.append(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode())
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    out.write(b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets))
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root {len(objs)} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


HEADER = "Hanbit Market Policy Guide - Internal"
left = ["Refunds are issued within 3", "business days after the", "returned item passes inspec-", "tion at the warehouse."]
right = ["Shipping is free for orders", "over 50,000 KRW. Jeju and", "island addresses add a", "3,000 KRW surcharge."]
page1 = [(50, 800, HEADER), (270, 30, "Page 1 of 3")]
for i, (l, r) in enumerate(zip(left, right)):  # 조판 프로그램이 한 줄씩 가로로 찍었다
    page1 += [(50, 740 - 14 * i, l), (320, 740 - 14 * i, r)]
page2 = [(50, 800, HEADER), (270, 30, "Page 2 of 3"), (50, 740, "Points expire one year after"), (50, 726, "the day they are earned.")]
page3: list[tuple[int, int, str]] = []  # 스캔한 쪽: 글자 없이 그림만 있는 쪽을 흉내 낸다

reader = PdfReader(io.BytesIO(make_pdf([page1, page2, page3])))

# ------------------------------------------------------------ 1. 그냥 extract_text()
print("[1] page.extract_text() 그대로")
raw_pages = [p.extract_text() for p in reader.pages]
for n, t in enumerate(raw_pages, start=1):
    print(f"--- {n}쪽 ({len(t)}자)")
    print(t if t else "(빈 문자열)")
print("""
    문제 넷
     a. 2단 편집이 가로로 섞였다: 'Refunds are issued within 3 Shipping is free for orders'
        → '3 Shipping' 이라는, 원문에 없는 말이 생겼다.
     b. 머리글과 쪽 번호가 쪽마다 본문에 끼어든다.
     c. 줄 끝에서 나뉜 낱말(inspec- / tion)과 줄바꿈이 그대로 남는다.
     d. 3쪽은 빈 문자열이다. 오류가 아니라 '글자가 없는 쪽'이다(스캔본). 조용히 사라진다.""")

# ------------------------------------------------------------ 2. 좌표를 써서 고친다
print("\n[2] 좌표를 이용한 추출")


def fragments(page) -> list[tuple[float, float, str]]:
    """글 조각을 (x, y, 글) 로 모은다.

    PDF 의 내용은 '이 좌표로 가서(Tm) 이 글을 찍어라(Tj)' 같은 명령의 나열이다.
    visitor_operand_before 는 pypdf 가 명령을 하나 처리할 때마다 불러 주는 함수다.
    """
    out: list[tuple[float, float, str]] = []

    def visit(op, args, cm, tm):
        if op == b"Tj":  # 글을 찍는 명령
            text = args[0].original_bytes.decode("latin-1").strip()  # 이 PDF 는 글꼴이 단순해 바이트가 곧 글자다
            if text:
                out.append((float(tm[4]), float(tm[5]), text))  # tm[4], tm[5] 가 x, y 좌표

    page.extract_text(visitor_operand_before=visit)
    return out


all_frags = [fragments(p) for p in reader.pages]

# b. 머리글·바닥글: 여러 쪽에서 같은 위치에 반복되는 글. 쪽 번호는 숫자를 지우고 비교한다.
def shape(text: str) -> str:
    return "".join("#" if ch.isdigit() else ch for ch in text)


repeated = Counter((round(y), shape(t)) for frags in all_frags for _, y, t in frags)
texts: list[str] = []
for n, frags in enumerate(all_frags, start=1):
    if not frags:
        print(f"    {n}쪽: 글자 없음 → OCR 대상으로 따로 기록한다 (버리지 않는다)")
        continue
    body = [(x, y, t) for x, y, t in frags if repeated[(round(y), shape(t))] < 2]
    # a. 단 나누기: x 좌표가 쪽의 가운데(297)보다 왼쪽인 것을 먼저, 그다음 오른쪽. 각 단 안에서는 위에서 아래로.
    columns = [sorted([f for f in body if f[0] < 297], key=lambda f: -f[1]), sorted([f for f in body if f[0] >= 297], key=lambda f: -f[1])]
    for col in columns:
        if not col:
            continue
        # c. 줄 잇기: 하이픈으로 끝난 줄은 붙이고, 나머지는 한 칸 띄워 잇는다
        para = ""
        for _, _, t in col:
            para = para[:-1] + t if para.endswith("-") else (para + " " + t).strip()
        texts.append(para)
        print(f"    {n}쪽 단락: {para}")

print("""
    고친 것: 단을 나눠 읽기 순서를 바로잡았고, 반복되는 머리글·쪽 번호를 뺐고, 줄을 문단으로 이었다.
    이런 규칙을 문서 종류마다 손으로 짜는 대신, 쪽의 배치를 분석해 제목·문단·표·그림을 구분해 주는
    '레이아웃 인식 파서'를 쓰는 것이 요즘의 표준이다. 원리는 같다: 글자의 좌표와 모양으로 구조를 되살린다.""")

# ------------------------------------------------------------ 3. 파싱 결과를 믿기 전에 확인할 것
empty = [n for n, t in enumerate(raw_pages, start=1) if len(t.strip()) < 20]
print(f"[3] 품질 점검: 전체 {len(raw_pages)}쪽 중 글자가 거의 없는 쪽 = {empty}")
print("    색인 전에 '쪽당 글자 수'만 세어 봐도 스캔본, 깨진 글꼴, 빈 추출을 잡아낼 수 있다.")
