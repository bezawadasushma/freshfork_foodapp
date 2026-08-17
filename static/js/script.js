// FreshFork - front-end interactions

document.addEventListener("DOMContentLoaded", () => {
  const addButtons = document.querySelectorAll(".btn-add");
  const cartBadge = document.getElementById("cart-badge");

  addButtons.forEach((btn) => {
    btn.addEventListener("click", async () => {
      const itemId = btn.dataset.itemId;

      try {
        const response = await fetch(`/add-to-cart/${itemId}`, {
          method: "POST",
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await response.json();

        if (data.success) {
          if (cartBadge) cartBadge.textContent = data.cart_count;

          const original = btn.textContent;
          btn.textContent = "Added ✓";
          btn.classList.add("added");
          btn.disabled = true;

          setTimeout(() => {
            btn.textContent = original;
            btn.classList.remove("added");
            btn.disabled = false;
          }, 900);
        }
      } catch (err) {
        console.error("Could not add item to cart:", err);
      }
    });
  });
});
