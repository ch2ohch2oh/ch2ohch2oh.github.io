// Chat version of the site: slash commands and a small search over the lists.
// Navigation itself is plain #links, so the page still works without this file.
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
}

const form = $("form");
const box = $("#ask");
const menu = $("#menu");
const nav = $("#nav");
form.hidden = false;

// Greeting
const hour = new Date().getHours();
$("#hi").textContent =
    hour < 5 ? "Up late?" : hour < 12 ? "Good morning." : hour < 18 ? "Good afternoon." : "Good evening.";

// Highlight the open chat, and close the sidebar on phones
function markCurrent() {
    const chat = $(".chat:target");
    const current = chat ? "#" + (chat.dataset.parent || chat.id) : null;
    $$("aside nav a").forEach((a) => {
        if (a.getAttribute("href") === current) a.setAttribute("aria-current", "page");
        else a.removeAttribute("aria-current");
    });
    if (innerWidth <= 700) nav.checked = false;
}
addEventListener("hashchange", markCurrent);
markCurrent();

// Copy buttons
function addCopy(reply) {
    const button = $("#copy-button").content.firstElementChild.cloneNode(true);
    button.addEventListener("click", async () => {
        await navigator.clipboard.writeText(reply.innerText);
        button.classList.add("done");
        setTimeout(() => button.classList.remove("done"), 900);
    });
    reply.after(button);
}
$$(".reply").forEach(addCopy);

// Slash commands, read from the links marked with data-command
const commands = $$("[data-command]").map((a) => ({
    name: "/" + a.dataset.command,
    hint: a.dataset.hint,
    link: a.getAttribute("href"),
}));
let shown = [];
let selected = 0;

function closeMenu() {
    menu.hidden = true;
    shown = [];
    box.setAttribute("aria-expanded", "false");
    box.removeAttribute("aria-activedescendant");
}

function select(index) {
    selected = index;
    [...menu.children].forEach((item, i) => item.setAttribute("aria-selected", i === index));
    box.setAttribute("aria-activedescendant", menu.children[index].id);
}

function run(command) {
    box.value = "";
    closeMenu();
    location.href = command.link;
}

function suggest() {
    const typed = box.value.toLowerCase();
    shown = typed.startsWith("/") ? commands.filter((c) => c.name.startsWith(typed)) : [];
    if (!shown.length) return closeMenu();
    menu.replaceChildren(
        ...shown.map((command, i) => {
            const item = el("li");
            item.id = "command-" + i;
            item.setAttribute("role", "option");
            item.append(el("b", "", command.name), el("span", "", command.hint));
            item.addEventListener("mousemove", () => selected !== i && select(i));
            item.addEventListener("mousedown", (e) => e.preventDefault());
            item.addEventListener("click", () => run(command));
            return item;
        })
    );
    menu.hidden = false;
    box.setAttribute("aria-expanded", "true");
    select(0);
}

box.addEventListener("input", suggest);
box.addEventListener("focus", suggest);
box.addEventListener("blur", closeMenu);
box.addEventListener("keydown", (e) => {
    if (menu.hidden || e.isComposing) return;
    if (e.key === "ArrowDown") select((selected + 1) % shown.length);
    else if (e.key === "ArrowUp") select((selected - 1 + shown.length) % shown.length);
    else if (e.key === "Enter") run(shown[selected]);
    else if (e.key === "Escape") closeMenu();
    else if (e.key === "Tab" && !e.shiftKey) {
        box.value = shown[selected].name;
        suggest();
    } else return;
    e.preventDefault();
});
addEventListener("keydown", (e) => {
    if (e.key !== "/" || e.metaKey || e.ctrlKey || e.altKey || e.target === box) return;
    e.preventDefault();
    box.value = "/";
    box.focus();
    suggest();
});

// Search
const splitWords = (text) => text.toLowerCase().match(/[a-z0-9]+/g) || [];
const items = $$(".items li").map((li) => ({ li, words: splitWords(li.textContent) }));
const ignored = new Set(
    splitWords(
        "a an the and or of for in on is are any do does did you your i me my to with about what which who how " +
            "show tell have has it that this there project projects tool tools something anything"
    )
);

function search(question) {
    const wanted = splitWords(question).filter((w) => w.length > 1 && !ignored.has(w));
    return items.filter((item) =>
        wanted.some((w) => item.words.some((word) => word.startsWith(w) || (word.length > 2 && w.startsWith(word))))
    );
}

function answer(question) {
    const reply = el("div", "reply");
    reply.setAttribute("role", "status");
    if (question.startsWith("/")) {
        const names = commands.map((c) => c.name).join(", ");
        reply.append(el("p", "", `There’s no ${question.split(/\s/)[0]} command. Try ${names}.`));
        return reply;
    }
    const hits = search(question);
    if (!hits.length) {
        reply.append(
            el("p", "", "I’m only a web page, so all I can do is search my projects. Try “mac”, “visa” or “csv”.")
        );
        return reply;
    }
    const list = el("ul");
    list.append(...hits.map((hit) => hit.li.cloneNode(true)));
    const wrapper = el("div", "items");
    wrapper.append(list);
    reply.append(el("p", "", hits.length > 1 ? "These might help:" : "This one:"), wrapper);
    return reply;
}

form.addEventListener("submit", (e) => {
    e.preventDefault();
    const question = box.value.trim();
    if (!question) return;
    const command = commands.find((c) => c.name === question.toLowerCase());
    if (command) return run(command);
    box.value = "";
    closeMenu();

    let chat = $(".chat:target");
    if (!chat) {
        chat = $("#chat");
        chat.replaceChildren(el("h2", "", "New chat"));
        location.hash = "chat";
    }
    const message = el("div", "me", question);
    const reply = answer(question);
    chat.append(message, reply);
    addCopy(reply);
    // Wait for the new chat to become visible before scrolling to it
    setTimeout(() => message.scrollIntoView({ block: "center" }), 30);
});
