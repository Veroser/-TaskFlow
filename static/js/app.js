// Небольшое усиление интерфейса: мобильное меню и закрытие уведомлений.
(function () {
  const toggle = document.querySelector("[data-sidebar-toggle]");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", () => sidebar.classList.toggle("open"));
    document.addEventListener("click", (event) => {
      if (
        sidebar.classList.contains("open") &&
        !sidebar.contains(event.target) &&
        !toggle.contains(event.target)
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  document.querySelectorAll("[data-toast-close]").forEach((button) => {
    button.addEventListener("click", () => {
      const toast = button.closest(".toast");
      if (toast) toast.remove();
    });
  });

  window.setTimeout(() => {
    document.querySelectorAll(".toast").forEach((toast) => {
      toast.style.transition = "opacity .3s ease";
      toast.style.opacity = "0";
      window.setTimeout(() => toast.remove(), 320);
    });
  }, 6000);
})();
