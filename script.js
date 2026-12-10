// Mobile menu toggle
const menuButton = document.querySelector(".menu-btn");
const links = document.querySelector(".links");

menuButton.addEventListener("click", () => {
  const open = links.classList.toggle("open");
  menuButton.setAttribute("aria-expanded", String(open));
});

links.addEventListener("click", (event) => {
  if (event.target.tagName === "A") {
    links.classList.remove("open");
    menuButton.setAttribute("aria-expanded", "false");
  }
});

// Robot Design slide deck
document.querySelectorAll(".deck").forEach((deck) => {
  const track = deck.querySelector(".deck-track");
  const prev = deck.querySelector(".prev");
  const next = deck.querySelector(".next");
  const now = deck.parentElement.querySelector(".deck-now");
  const total = track.children.length;
  const index = () => Math.round(track.scrollLeft / track.clientWidth);
  const update = () => {
    const i = index();
    if (now) now.textContent = String(i + 1);
    prev.disabled = i <= 0;
    next.disabled = i >= total - 1;
  };
  const go = (d) => track.scrollTo({ left: (index() + d) * track.clientWidth });
  prev.addEventListener("click", () => go(-1));
  next.addEventListener("click", () => go(1));
  track.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") { e.preventDefault(); go(-1); }
    if (e.key === "ArrowRight") { e.preventDefault(); go(1); }
  });
  track.addEventListener("scroll", () => requestAnimationFrame(update));
  update();
});
