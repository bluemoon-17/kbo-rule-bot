import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "my_data"))
INDEX_DIR = Path(os.getenv("INDEX_DIR", BASE_DIR / "index_my"))
PRIMARY_EMBED_MODEL = os.getenv("EMBED_MODEL", "qwen3-embedding:0.6b")
FALLBACK_EMBED_MODELS = ["nomic-embed-text", "all-minilm"]
BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "16"))


def load_file(file_path: Path) -> list[Document]:
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader

        loader = PyPDFLoader(str(file_path))
        docs = loader.load()
    elif suffix in {".txt", ".md"}:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        docs = [Document(page_content=text, metadata={"source": file_path.name})]
    else:
        return []

    for d in docs:
        d.metadata["source"] = file_path.name
    return docs


def load_all(data_dir: Path) -> list[Document]:
    if not data_dir.exists():
        raise FileNotFoundError(f"데이터 폴더가 없습니다: {data_dir}")

    files = sorted(
        [
            p
            for p in data_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".pdf", ".txt", ".md"}
        ]
    )
    if not files:
        raise FileNotFoundError(f"처리할 문서(.pdf, .txt, .md)가 없습니다: {data_dir}")

    all_docs: list[Document] = []
    for idx, f in enumerate(files, start=1):
        got = load_file(f)
        print(f"  ① {f.name:<32} → Document {len(got)}개")
        all_docs.extend(got)
    return all_docs


def split(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=80,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    lengths = [len(c.page_content) for c in chunks]
    avg_len = round(sum(lengths) / len(lengths)) if lengths else 0
    max_len = max(lengths) if lengths else 0
    print(
        f"  ② 분할 → 청크 {len(chunks)}개 · 평균 {avg_len}자 · 가장 긴 것 {max_len}자"
    )
    return chunks


def show_chunks(chunks: list[Document], limit: int = 5) -> None:
    print(f"  ③ 청크 미리보기 (상위 {min(limit, len(chunks))}개)")
    for i, c in enumerate(chunks[:limit]):
        preview = c.page_content.replace("\n", " ")[:90]
        print(f"     [{i}] metadata={c.metadata} | {preview}...")


def save_vectorstore(store: FAISS, target_dir: Path) -> None:
    try:
        from faiss_io import save_index

        save_index(store, str(target_dir))
    except ImportError:
        target_dir.mkdir(parents=True, exist_ok=True)
        store.save_local(str(target_dir))


def build_store_with_batches(chunks: list[Document], model_name: str) -> FAISS:
    emb = OllamaEmbeddings(model=model_name)
    store: FAISS | None = None

    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i : i + BATCH_SIZE]
        for attempt in range(3):
            try:
                if store is None:
                    store = FAISS.from_documents(batch, emb)
                else:
                    store.add_documents(batch)
                break
            except Exception as exc:
                msg = str(exc)
                if attempt < 2:
                    print(
                        f"     [경고] {i}~{i + len(batch)} 청크 재시도 ({attempt + 1}/3) [{model_name}]: {msg}"
                    )
                    time.sleep(2)
                else:
                    raise RuntimeError(f"[{model_name}] 배치 임베딩 실패: {msg}") from exc

        done = min(i + BATCH_SIZE, len(chunks))
        if (i // BATCH_SIZE + 1) % 10 == 0 or done == len(chunks):
            print(f"     진행 ({model_name}): {done}/{len(chunks)} 청크 완료")

    if store is None:
        raise RuntimeError("임베딩된 청크가 없습니다.")
    return store


def main() -> None:
    show_only = "--show" in sys.argv
    print(f"입력 : {DATA_DIR.name}   → 출력 : {INDEX_DIR.name}/   (임베딩 {PRIMARY_EMBED_MODEL})")

    docs = load_all(DATA_DIR)
    chunks = split(docs)

    if show_only:
        show_chunks(chunks)
        return

    print(f"  ④ 임베딩 중… (청크 {len(chunks)}개 — 배치 크기 {BATCH_SIZE})")

    models_to_try = [PRIMARY_EMBED_MODEL] + [
        m for m in FALLBACK_EMBED_MODELS if m != PRIMARY_EMBED_MODEL
    ]
    last_err: Exception | None = None
    store: FAISS | None = None

    for model_name in models_to_try:
        try:
            store = build_store_with_batches(chunks, model_name)
            if model_name != PRIMARY_EMBED_MODEL:
                print(
                    f"  [안내] '{PRIMARY_EMBED_MODEL}' 러너 오류로 '{model_name}' 모델을 사용해 인덱스를 생성했습니다."
                )
            break
        except Exception as exc:
            last_err = exc
            print(f"  [오류] '{model_name}' 임베딩 실패: {exc}")

    if store is None:
        raise RuntimeError(
            f"모든 임베딩 모델 시도 실패. Ollama 앱/서버 실행 상태와 모델 설치 여부를 확인하세요. 마지막 오류: {last_err}"
        )

    save_vectorstore(store, INDEX_DIR)
    print(f"  ⑤ 저장 완료 → {INDEX_DIR.resolve()}")


if __name__ == "__main__":
    main()