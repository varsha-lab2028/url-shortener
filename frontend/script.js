//accessing the HTML elements
const form = document.getElementById("shorten-form");
const urlInput = document.getElementById("url-input");
const shortenButton = document.getElementById("shorten-button");

const result = document.getElementById("result");
const shortUrl = document.getElementById("short-url");
const copyButton = document.getElementById("copy-button");
const refreshButton = document.getElementById("refresh-button");

const message = document.getElementById("message");
const statsMessage = document.getElementById("stats-message");

let currentCode = null;

// creating a reusable message function
function showMessage(element, text, type = "") {
    element.textContent = text;
    element.className = type;
}

//creating a reusable API request function
async function fetchJson(url, options = {}) {

    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : "Request failed. Check your input."
        );
    }

    return data;
}

//implementing statistics retrieval 
async function loadStats() {

    showMessage(statsMessage, "Loading statistics...");

    try {
        const data = await fetchJson(
            `/stats/${encodeURIComponent(currentCode)}`
        );

        document.getElementById("clicks").textContent =
            data.clicks;

        document.getElementById("code").textContent =
            data.code;

        document.getElementById("original-url").textContent =
            data.original_url;

        document.getElementById("created-at").textContent =
            data.created_at;

        showMessage(statsMessage, "");

    } catch (error) {
        showMessage(statsMessage, error.message, "error");
    }
}

//implementing URL shortening 
form.addEventListener("submit", async (event) => {

    event.preventDefault();

    if (shortenButton.disabled) return;

    shortenButton.disabled = true;
    refreshButton.disabled = true;

    shortenButton.textContent = "Shortening...";
    result.hidden = true;

    showMessage(message, "");

    try {

        const data = await fetchJson("/shorten", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                url: urlInput.value.trim()
            })
        });

        currentCode = data.code;

        shortUrl.textContent = data.short_url;
        shortUrl.href = data.short_url;

        for (const id of ["clicks", "code", "original-url", "created-at"]) {
            document.getElementById(id).textContent = "—";
        }

        result.hidden = false;

        showMessage(
            message,
            data.created
                ? "Short URL created!"
                : "Existing short URL found!",
            "success"
        );

        await loadStats();

    } catch (error) {

        showMessage(message, error.message, "error");

    } finally {

        shortenButton.disabled = false;
        refreshButton.disabled = false;

        shortenButton.textContent = "Shorten URL";
    }
});

//implementing copy to clipboard option
copyButton.addEventListener("click", async () => {

    try {

        await navigator.clipboard.writeText(shortUrl.href);

        showMessage(message, "Link copied!", "success");

    } catch {

        showMessage(
            message,
            "Could not copy. Select and copy the link manually.",
            "error"
        );
    }
});

//implementing refresh statistics button
refreshButton.addEventListener("click", async () => {

    if (!currentCode || refreshButton.disabled) return;

    shortenButton.disabled = true;
    refreshButton.disabled = true;

    try {

        await loadStats();

    } finally {

        shortenButton.disabled = false;
        refreshButton.disabled = false;
    }
});