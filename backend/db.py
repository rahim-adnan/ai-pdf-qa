import os
import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    conn = psycopg.connect(DATABASE_URL)
    register_vector(conn)
    return conn


def save_document(filename):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO documents (filename) VALUES (%s) RETURNING id;",
                (filename,)
            )
            document_id = cur.fetchone()[0]
    return document_id


def save_chunks(document_id, chunks, embeddings):
    with get_connection() as conn:
        with conn.cursor() as cur:
            for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                cur.execute(
                    "INSERT INTO chunks (document_id, chunk_index, content, page, embedding) VALUES (%s, %s, %s, %s, %s);",
                    (document_id, index, chunk["text"], chunk["page"], np.array(embedding))
                )


def find_similar_chunks(document_id, question_embedding, limit=4):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT content, page
                FROM chunks
                WHERE document_id = %s
                ORDER BY embedding <=> %s
                LIMIT %s;
                """,
                (document_id, np.array(question_embedding), limit)
            )
            rows = cur.fetchall()
    return [{"text": row[0], "page": row[1]} for row in rows]


def ping_database():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM documents;")
            return cur.fetchone()[0]


def save_chat(document_id, question, answer):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO chat_history (document_id, question, answer) VALUES (%s, %s, %s);",
                (document_id, question, answer)
            )


def get_chat_history(document_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT question, answer, asked_at
                FROM chat_history
                WHERE document_id = %s
                ORDER BY asked_at;
                """,
                (document_id,)
            )
            return cur.fetchall()


if __name__ == "__main__":
    doc_id = save_document("full_test.pdf")
    print("Saved document:", doc_id)

    fake_chunks = [
        {"text": "First piece of text.", "page": 1},
        {"text": "Second piece of text.", "page": 2},
    ]
    fake_embeddings = [[0.1] * 384, [0.9] * 384]
    save_chunks(doc_id, fake_chunks, fake_embeddings)
    print("Saved 2 chunks")

    fake_question = [0.8] * 384
    print("Most similar:", find_similar_chunks(doc_id, fake_question, limit=1))

    save_chat(doc_id, "Test question?", "Test answer.")
    print("History:", get_chat_history(doc_id))