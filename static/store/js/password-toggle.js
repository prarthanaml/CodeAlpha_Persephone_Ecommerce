
document.addEventListener("DOMContentLoaded", function () {
    const passwordFields = document.querySelectorAll(
        'input[type="password"]'
    );

    const eyeIcon = `
        <svg viewBox="0 0 24 24" width="21" height="21"
             fill="none" stroke="currentColor"
             stroke-width="1.7" stroke-linecap="round"
             stroke-linejoin="round" aria-hidden="true">
            <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/>
            <circle cx="12" cy="12" r="3"/>
        </svg>
    `;

    const eyeOffIcon = `
        <svg viewBox="0 0 24 24" width="21" height="21"
             fill="none" stroke="currentColor"
             stroke-width="1.7" stroke-linecap="round"
             stroke-linejoin="round" aria-hidden="true">
            <path d="M3 3l18 18"/>
            <path d="M10.6 10.6a2 2 0 0 0 2.8 2.8"/>
            <path d="M9.9 5.2A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a14 14 0 0 1-3.1 3.8"/>
            <path d="M6.2 6.2C3.5 8 2 12 2 12s3.6 7 10 7a10.8 10.8 0 0 0 3-.4"/>
        </svg>
    `;

    passwordFields.forEach(function (field) {
        const wrapper = document.createElement("div");

        wrapper.style.position = "relative";
        wrapper.style.width = "100%";

        field.parentNode.insertBefore(wrapper, field);
        wrapper.appendChild(field);

        field.style.paddingRight = "48px";

        const toggleButton = document.createElement("button");

        toggleButton.type = "button";
        toggleButton.innerHTML = eyeIcon;
        toggleButton.setAttribute("aria-label", "Show password");
        toggleButton.title = "Show password";

        Object.assign(toggleButton.style, {
            position: "absolute",
            right: "12px",
            top: "50%",
            transform: "translateY(-50%)",
            border: "none",
            background: "transparent",
            cursor: "pointer",
            color: "#B69A72",
            padding: "5px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center"
        });

        toggleButton.addEventListener("mouseenter", function () {
            toggleButton.style.color = "#38291F";
        });

        toggleButton.addEventListener("mouseleave", function () {
            toggleButton.style.color = "#B69A72";
        });

        wrapper.appendChild(toggleButton);

        toggleButton.addEventListener("click", function () {
            const isPassword = field.type === "password";

            field.type = isPassword ? "text" : "password";
            toggleButton.innerHTML = isPassword ? eyeOffIcon : eyeIcon;

            toggleButton.setAttribute(
                "aria-label",
                isPassword ? "Hide password" : "Show password"
            );

            toggleButton.title = isPassword
                ? "Hide password"
                : "Show password";
        });
    });
});
