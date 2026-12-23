const bookList = document.querySelector("#book-list");
const searchInput = document.querySelector("#search-input");
const form = document.querySelector("#add-book-form");
const titleInput = document.querySelector("#book-title");
const authorInput = document.querySelector("#book-author");
const formMessage = document.querySelector("#form-message");
const libraryStatus = document.querySelector("#library-status");
const filterButtons = [...document.querySelectorAll(".filter-button")];
let activeFilter = "all";
let books = [];

async function apiRequest(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `Request failed (${response.status}).`);
  return result;
}

async function loadBooks() {
  try {
    books = await apiRequest("/api/books");
    render();
  } catch (error) {
    libraryStatus.textContent = `Could not load books: ${error.message}`;
    render();
  }
}

function render() {
  const query = searchInput.value.trim().toLocaleLowerCase();
  const filteredBooks = books.filter((book) => {
    const matchesTitle = book.title.toLocaleLowerCase().includes(query);
    const matchesStatus = activeFilter === "all"
      || (activeFilter === "available" && !book.issued)
      || (activeFilter === "issued" && book.issued);
    return matchesTitle && matchesStatus;
  });

  document.querySelector("#total-count").textContent = books.length;
  document.querySelector("#available-count").textContent = books.filter((book) => !book.issued).length;
  document.querySelector("#issued-count").textContent = books.filter((book) => book.issued).length;

  if (!filteredBooks.length) {
    const hasBooks = books.length > 0;
    bookList.innerHTML = `
      <div class="empty-state">
        <span class="empty-icon" aria-hidden="true">${hasBooks ? "⌕" : "▤"}</span>
        <h3>${hasBooks ? "No books found" : "Your shelves are waiting"}</h3>
        <p>${hasBooks ? "Try another title or change the selected filter." : "Add your first book to start your collection."}</p>
      </div>`;
    return;
  }

  bookList.replaceChildren(...filteredBooks.map(createBookRow));
}

function createBookRow(book) {
  const row = document.createElement("article");
  row.className = "book-row";

  const info = document.createElement("div");
  info.className = "book-info";
  const cover = document.createElement("span");
  cover.className = "book-cover";
  cover.setAttribute("aria-hidden", "true");
  cover.textContent = book.title.trim().charAt(0).toLocaleUpperCase();

  const details = document.createElement("div");
  details.style.minWidth = "0";
  const title = document.createElement("h3");
  title.className = "book-title";
  title.textContent = book.title;
  const author = document.createElement("p");
  author.className = "book-author";
  author.textContent = book.author || "Author not listed";
  details.append(title, author);
  info.append(cover, details);

  const status = document.createElement("span");
  status.className = `book-status${book.issued ? " issued" : ""}`;
  status.textContent = book.issued ? "On loan" : "Available";

  const action = document.createElement("button");
  action.type = "button";
  action.className = `book-action${book.issued ? " return-action" : ""}`;
  action.dataset.bookId = book.id;
  action.dataset.action = book.issued ? "return" : "issue";
  action.textContent = book.issued ? "Return book" : "Issue book";
  action.setAttribute("aria-label", `${book.issued ? "Return" : "Issue"} ${book.title}`);

  row.append(info, status, action);
  return row;
}

document.querySelector("#show-form-button").addEventListener("click", () => {
  form.hidden = false;
  titleInput.focus();
});

document.querySelector("#hide-form-button").addEventListener("click", () => {
  form.hidden = true;
  formMessage.textContent = "";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const title = titleInput.value.trim();
  const author = authorInput.value.trim();
  if (!title) {
    formMessage.textContent = "Please enter a book title.";
    titleInput.focus();
    return;
  }

  try {
    const book = await apiRequest("/api/books", {
      method: "POST",
      body: JSON.stringify({ title, author }),
    });
    books.push(book);
    render();
    form.reset();
    form.hidden = true;
    formMessage.textContent = "";
    libraryStatus.textContent = `${title} added to your library.`;
  } catch (error) {
    formMessage.textContent = `Could not save this book: ${error.message}`;
  }
});

bookList.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-book-id]");
  if (!button) return;
  const book = books.find((item) => item.id === button.dataset.bookId);
  if (!book) return;

  const issued = button.dataset.action === "issue";
  try {
    const updatedBook = await apiRequest(`/api/books/${encodeURIComponent(book.id)}`, {
      method: "PATCH",
      body: JSON.stringify({ issued }),
    });
    books = books.map((item) => item.id === updatedBook.id ? updatedBook : item);
    render();
    libraryStatus.textContent = `${book.title} ${issued ? "issued" : "returned"}.`;
  } catch (error) {
    libraryStatus.textContent = `Could not update ${book.title}: ${error.message}`;
  }
});

searchInput.addEventListener("input", render);

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    activeFilter = button.dataset.filter;
    filterButtons.forEach((filterButton) => {
      const selected = filterButton === button;
      filterButton.classList.toggle("active", selected);
      filterButton.setAttribute("aria-pressed", String(selected));
    });
    loadBooks();
  });
});

render();
