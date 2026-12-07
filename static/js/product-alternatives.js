
/* SPORTSHOP - ALTERNATIVES FOR OUT OF STOCK */

(() => {
    const panel = document.getElementById(
        "ss-alt-on-demand"
    );

    if (!panel) return;

    const content = document.getElementById(
        "ss-alt-on-demand-content"
    );

    let requestVersion = 0;

    document.addEventListener(
        "sportshop:variant-available",
        () => {
            requestVersion += 1;
            panel.hidden = true;
            content.replaceChildren();
        }
    );

    document.addEventListener(
        "sportshop:variant-unavailable",
        async (event) => {
            const currentVersion = ++requestVersion;

            panel.hidden = false;

            content.textContent =
                "Đang tìm sản phẩm thay thế...";

            const url = new URL(
                panel.dataset.url,
                window.location.origin
            );

            const size = event.detail?.size || "";
            const surface = event.detail?.surface || "";

            if (size) {
                url.searchParams.set("size", size);
            }

            if (surface) {
                url.searchParams.set("surface", surface);
            }

            try {
                const response = await fetch(
                    url.toString(),
                    {
                        credentials: "same-origin",
                        cache: "no-store",
                        headers: {
                            "X-Requested-With":
                                "XMLHttpRequest"
                        }
                    }
                );

                if (!response.ok) {
                    throw new Error(
                        "Cannot load alternative products"
                    );
                }

                const html = await response.text();

                if (currentVersion === requestVersion) {
                    content.innerHTML = html;
                }

            } catch (error) {
                console.error(
                    "SportShop alternatives:",
                    error
                );

                if (currentVersion === requestVersion) {
                    content.textContent =
                        "Không thể tải gợi ý thay thế. " +
                        "Vui lòng thử lại.";
                }
            }
        }
    );
})();
