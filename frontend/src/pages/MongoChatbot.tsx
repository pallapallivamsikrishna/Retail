function MongoChatbot() {
  return (
    <main style={{ margin: "-20px", minHeight: "calc(100vh - 40px)" }}>
      <iframe
        title="MongoDB Retail Chatbot"
        src="http://127.0.0.1:5174/"
        style={{
          display: "block",
          width: "100%",
          minHeight: "calc(100vh - 40px)",
          border: 0,
        }}
      />
    </main>
  );
}

export default MongoChatbot;
