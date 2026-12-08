# backend/qa_engine.py
import os
from langchain_groq import ChatGroq
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import db


class QAEngine:
    def __init__(self):
        self.llm = ChatGroq(
            model="openai/gpt-oss-20b",
            api_key=os.environ["GROQ_API_KEY"]
        )
        self.embeddings = FastEmbedEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        prompt = ChatPromptTemplate.from_template("""
You are a helpful assistant. Answer the question based only on the context below.
If you don't know the answer from the context, say "I don't know".

Context: {context}

Question: {question}
""")
        self.chain = prompt | self.llm | StrOutputParser()

    def build_index(self, filename, chunks):
        texts = [chunk["text"] for chunk in chunks]
        embeddings = self.embeddings.embed_documents(texts)
        document_id = db.save_document(filename)
        db.save_chunks(document_id, chunks, embeddings)
        return document_id

    def ask(self, document_id, question):
        question_embedding = self.embeddings.embed_query(question)
        pieces = db.find_similar_chunks(document_id, question_embedding)
        if not pieces:
            raise ValueError("Document not found. Upload a PDF first.")
        context = "\n\n".join(piece["text"] for piece in pieces)
        answer = self.chain.invoke({"context": context, "question": question})
        db.save_chat(document_id, question, answer)
        sources = [{"page": piece["page"], "snippet": piece["text"][:200]} for piece in pieces]
        return answer, sources