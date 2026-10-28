const categoriesEl = document.getElementById("categories");
const listEl = document.getElementById("article-list");
const messagesEl = document.getElementById("messages");
const suggestionsEl = document.getElementById("suggestions");
let articles = [];
let activeArticle = null;
let activeCategory = "All topics";
let selectionVersion = 0;

async function getJSON(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

function addMessage(text, role, sectionId = null, metadata = null) {
  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;
  const content = document.createElement("span");
  content.textContent = text;
  bubble.appendChild(content);
  if (sectionId) {
    const source = document.createElement("button");
    source.className = "source";
    source.textContent = "View source in article";
    source.addEventListener("click", () => {
      const section = document.getElementById(`section-${sectionId}`);
      if (section) {
        section.scrollIntoView({ behavior: "smooth", block: "center" });
        section.classList.add("highlight");
        setTimeout(() => section.classList.remove("highlight"), 1800);
      }
    });
    bubble.appendChild(source);
  }
  if (metadata?.provider) {
    const info = document.createElement("small");
    info.className = "answer-meta";
    info.textContent = `Answered with ${metadata.provider} • ${(metadata.elapsed_ms / 1000).toFixed(2)}s`;
    bubble.appendChild(info);
  }
  if (metadata?.source_url) {
    try {
      const url = new URL(metadata.source_url);
      if (url.protocol === "https:" && url.hostname === "medlineplus.gov") {
        const link = document.createElement("a");
        link.className = "source-link";
        link.href = url.href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = `MedlinePlus source: ${metadata.source_title || "Article"}`;
        bubble.appendChild(link);
      }
    } catch (_) { /* ignore invalid source URL */ }
  }
  messagesEl.appendChild(bubble);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderNavigation() {
  const categories = ["All topics", ...new Set(articles.map(a => a.category))];
  categoriesEl.replaceChildren();
  categories.forEach(category => {
    const button = document.createElement("button");
    button.className = `category ${category === activeCategory ? "active" : ""}`;
    button.textContent = category;
    button.addEventListener("click", () => {
      activeCategory = category;
      renderNavigation();
    });
    categoriesEl.appendChild(button);
  });
  listEl.replaceChildren();
  articles.filter(a => activeCategory === "All topics" || a.category === activeCategory).forEach(article => {
    const button = document.createElement("button");
    button.className = `article-link ${activeArticle?.id === article.id ? "active" : ""}`;
    button.textContent = article.title;
    button.addEventListener("click", () => openArticle(article.id));
    listEl.appendChild(button);
  });
}

async function openArticle(id) {
  const version = ++selectionVersion;
  try {
    const article = await getJSON(`/api/articles/${encodeURIComponent(id)}`);
    if (version !== selectionVersion) return;
    activeArticle = article;
    document.getElementById("article-category").textContent = article.category;
    document.getElementById("article-title").textContent = article.title;
    document.getElementById("article-summary").textContent = article.summary;
    const sectionsEl = document.getElementById("article-sections");
    sectionsEl.replaceChildren();
    article.sections.forEach(section => {
      const wrapper = document.createElement("section");
      wrapper.id = `section-${section.id}`;
      const heading = document.createElement("h3");
      heading.textContent = section.heading;
      const blocks = String(section.text || "").split(/\n\s*\n/).filter(Boolean);
      wrapper.appendChild(heading);
      for (const block of blocks) {
        const paragraph = document.createElement("p");
        paragraph.textContent = block;
        if (block.startsWith("• ")) paragraph.className = "article-list-item";
        wrapper.appendChild(paragraph);
      }
      sectionsEl.appendChild(wrapper);
    });
    const sourceArea = document.getElementById("article-source");
    sourceArea.replaceChildren();
    const url = article.source?.url;
    if (url) {
      try {
        const parsed = new URL(url);
        if (parsed.protocol === "https:" && parsed.hostname === "medlineplus.gov") {
          const link = document.createElement("a");
          link.href = parsed.href;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.textContent = "Read original on MedlinePlus ↗";
          sourceArea.appendChild(link);
        }
      } catch (_) { /* ignore invalid source URLs */ }
    }
    document.getElementById("context-label").textContent = `Reading: ${article.title}`;
    messagesEl.replaceChildren();
    addMessage(`I am following “${article.title}”. Choose a suggested question or ask about this article.`, "bot");
    suggestionsEl.replaceChildren();
    article.suggested_questions.forEach(question => {
      const button = document.createElement("button");
      button.textContent = question;
      button.addEventListener("click", () => askQuestion(question));
      suggestionsEl.appendChild(button);
    });
    renderNavigation();
  } catch (error) {
    if (version === selectionVersion) addMessage(`Could not load article: ${error.message}`, "bot");
  }
}

async function askQuestion(question) {
  if (!activeArticle || !question.trim()) return;
  const articleId = activeArticle.id;
  const version = selectionVersion;
  addMessage(question, "user");
  document.getElementById("question").value = "";
  try {
    const result = await getJSON("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ article_id: articleId, question })
    });
    if (version === selectionVersion && activeArticle?.id === result.article_id) {
      addMessage(result.answer, "bot", result.source_section_id, result);
    }
  } catch (error) {
    if (version === selectionVersion) addMessage(`Unable to answer: ${error.message}`, "bot");
  }
}

document.getElementById("chat-form").addEventListener("submit", event => {
  event.preventDefault();
  askQuestion(document.getElementById("question").value.trim());
});

async function initialize() {
  try {
    articles = await getJSON("/api/articles");
    renderNavigation();
    if (articles.length) await openArticle(articles[0].id);
  } catch (error) {
    document.getElementById("article-title").textContent = "Unable to load articles";
    addMessage(error.message, "bot");
  }
}
initialize();
