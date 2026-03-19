let currentCard = null;

function lookup() {
  let name = document.getElementById("search").value;

  fetch(`/lookup?name=${name}`)
    .then(res => res.json())
    .then(data => {
      currentCard = data;

      let buy = (data.market_price * 0.6).toFixed(2);

      document.getElementById("result").innerHTML = `
        <h3>${data.name}</h3>
        <p>$${data.market_price}</p>
        <button onclick="addInventory()">Add</button>
      `;
    });
}

function addInventory() {
  fetch("/add_inventory", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      card_id: currentCard.id,
      quantity: 1,
      condition: "NM",
      market_price: currentCard.market_price,
      buy_price: currentCard.market_price * 0.6
    })
  }).then(() => alert("Added!"));
}

function loadInventory() {
  fetch("/inventory")
    .then(res => res.json())
    .then(data => {
      document.getElementById("inventory").innerHTML =
        data.map(i => `<p>${i[0]} x${i[1]}</p>`).join("");
    });
}
