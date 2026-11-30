const availableNode = document.getElementById("available");
const ordersNode = document.getElementById("orders");
const messageNode = document.getElementById("message");
const form = document.getElementById("order-form");
const button = document.getElementById("order-button");
let refreshGeneration = 0;

async function refresh() {
  const generation = ++refreshGeneration;
  try {
    const availableResponse = await fetch("/available");
    const ordersResponse = await fetch("/orders");
    if (generation !== refreshGeneration) {
      return;
    }
    if (availableResponse.ok) {
      const data = await availableResponse.json();
      availableNode.textContent = data.available;
    }
    if (ordersResponse.ok) {
      const data = await ordersResponse.json();
      ordersNode.replaceChildren();
      for (const order of data.orders) {
        const li = document.createElement("li");
        li.textContent = "#" + order.id + " " + order.name + " — " + order.qty;
        ordersNode.appendChild(li);
      }
    }
  } catch (error) {
    // Leave the last numbers on screen if a poll misses the server.
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  button.textContent = "Ordering…";
  messageNode.hidden = true;
  try {
    const response = await fetch("/order", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: document.getElementById("name").value,
        qty: Number(document.getElementById("qty").value),
      }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      messageNode.hidden = false;
      messageNode.textContent =
        (data.error && data.error.message) || "Order failed.";
    }
  } catch (error) {
    messageNode.hidden = false;
    messageNode.textContent = "Could not reach the server.";
  } finally {
    button.disabled = false;
    button.textContent = "Order";
  }
  await refresh();
});

refresh();
setInterval(refresh, 500);
