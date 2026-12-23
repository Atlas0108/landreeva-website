// Contact form: emails each message to EMAIL through FormSubmit (https://formsubmit.co).
(function () {
  var EMAIL = "hello@landreeva.com";
  // Capture phase, so this runs instead of Webflow's own form handler.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (form.id !== "email-form") return;
    event.preventDefault();
    event.stopImmediatePropagation();

    var wrap = form.parentElement;
    var done = wrap.querySelector(".w-form-done");
    var fail = wrap.querySelector(".w-form-fail");
    var button = form.querySelector('[type="submit"]');
    if (button.disabled) return;
    var label = button.value;
    var data = { _subject: "New message from landreeva.com", _template: "table" };
    new FormData(form).forEach(function (value, key) { data[key] = value; });
    data._replyto = data.Email;

    button.disabled = true;
    button.value = button.getAttribute("data-wait") || label;
    fail.style.display = "none";
    fetch("https://formsubmit.co/ajax/" + EMAIL, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(data)
    })
      .then(function (response) { return response.json(); })
      .then(function (result) {
        if (String(result.success) !== "true") throw new Error(result.message);
        form.style.display = "none";
        done.style.display = "block";
        done.focus();
      })
      .catch(function (error) {
        console.error("Contact form:", error);
        fail.style.display = "block";
        fail.focus();
      })
      .finally(function () {
        button.disabled = false;
        button.value = label;
      });
  }, true);
})();
