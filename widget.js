(function() {
    const e = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" || window.location.protocol === "file:";
    const k_cfg = window.RAG_WIDGET_CONFIG || {};
    const _isRenderHost = window.location.hostname.endsWith(".onrender.com");
    const t = k_cfg.baseUrl || (e ? "http://127.0.0.1:8000" : (_isRenderHost ? window.location.origin : "https://max-tier-but-mid-backend-widget-f2mc.onrender.com"));
    const n = t + "/chat/stream";
    const r = t + "/config";
    const o = t + "/lead";
    let l = k_cfg.publicToken || "";
    const CONSENT_VERSION = "v2.0";
    const NOTICE_STORAGE_KEY = "ranfie_notice_v2_seen";
    let i = "Clinic Assistant";
    let a = ["Treatment Pricing", "Emergency Dentist", "Opening Hours"];
    let s = "Hi! Ask me about treatments, prices or opening hours.";
    let c = "#1A1A1A";
    let d = "#B8860B";
    let p = "#ffffff";
    let m = "#1f2937";
    let g = "";
    let clinicPhone = "";
    let clinicEmail = "";
    let logoUrl = null;
    let openDays = [1, 2, 3, 4, 5];
    let openHour = 8;
    let closeHour = 18;
    let bubbleOpenText = "Got a question? Ask me 👋";
    let bubbleClosedText = "We’re closed, but I can help now";
    let preparedByLabel = "Prepared by RanFie";
    let limitTitle = "You've reached today's chat limit.";
    let limitSubtext = "If you need assistance in the meantime, our practice is available to help:";
    let emergencyCfg = {
        number: "999",
        urgent_label: "NHS 111",
        urgent_number: "111",
        card_title: "Dental Emergency",
        card_text: "Call 999 or go to A&E only for trouble breathing or swallowing, serious swelling, or heavy bleeding that won't stop. For other urgent problems, including a knocked-out tooth, call the clinic or NHS 111.",
        form_title: "🚨 Need emergency dental care?",
        form_text: "Please call the clinic directly or call NHS 111 for urgent advice:",
        form_note: "Call 999 only for life-threatening problems like trouble breathing or heavy bleeding.",
        consent_text: "Emergency? Call 999.",
        footer_text: "Emergency? 999"
    };
    new URLSearchParams(window.location.search).get("demo");
    let h = k_cfg.privacyUrl || "https://ranfie.com/privacy";
    let u = "Direct";
    const b = new URLSearchParams(window.location.search);
    b.get("utm_source") ? u = b.get("utm_source") : b.get("source") ? u = b.get("source") : document.referrer && (u = document.referrer.includes("google") ? "Google Organic" : document.referrer.includes("facebook") ? "Facebook" : "Referral");
    let f = k_cfg.sessionLimit || 100;
    let x = k_cfg.dailyLimit || 100;
    let _limitUnlockTimer = null;
    let v = 0;
    let w = [];
    let k = [];
    let y = false;
    let $ = false;
    let E = new Set;
    let alreadyShownSuggestions = new Set;
    let S = [];
    const T = '<svg viewBox="0 0 24 24" fill="currentColor" style="width:24px; height:24px;"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg>';
    const B = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" style="width:20px; height:20px; display:block;"><path d="M18 6L6 18M6 6l12 12"/></svg>';
    const I = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="width:18px; height:18px; display:block;"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"></path><path d="M21 3v5h-5"></path></svg>';
    const C = '<svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="width:18px;height:18px;"><line x1="12" y1="19" x2="12" y2="5"></line><polyline points="5 12 12 5 19 12"></polyline></svg>';
    const L = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="width:14px; height:14px;"><path d="M4 4v7a4 4 0 004 4h12"></path><polyline points="16 11 20 15 16 19"></polyline></svg>';
    const z = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:18px; height:18px;"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>';
    const M = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:18px; height:18px;"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
    const N = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:18px;height:18px;"><rect x="2" y="5" width="20" height="14" rx="2"></rect><circle cx="8" cy="10.5" r="2"></circle><path d="M5 16a3 3 0 0 1 6 0"></path><line x1="14" y1="10" x2="18.5" y2="10"></line><line x1="14" y1="14" x2="18.5" y2="14"></line></svg>';
    const _ = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:18px;height:18px;"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>';

    function H(e) {
        if (e === null || e === void 0) return "";
        return String(e).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;")
    }

    function j(e) {
        try {
            const t = new URL(e, window.location.origin);
            const n = t.protocol.toLowerCase();
            if (["http:", "https:", "mailto:", "tel:"].includes(n)) return e
        } catch (e) {}
        return "#"
    }

    function A() {
        const inner = logoUrl
            ? `<img src="${j(logoUrl)}" alt="${H(i)}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">`
            : H(i.charAt(0));
        return `<div style="width:24px; height:24px; background:${d}; border-radius:50%; display:flex; align-items:center; justify-content:center; color:white; font-size:12px; font-weight:bold; flex-shrink:0; overflow:hidden; box-shadow: 0 2px 10px rgba(184,134,11,0.3);">${inner}</div>`
    }
    function renderHeaderLogo() {
        if (logoUrl) {
            return `<img src="${j(logoUrl)}" alt="${H(i)}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">`;
        }
        return H(i.charAt(0));
    }
    let F = A();
    const P = document.createElement("style");
    function buildWidgetCss() {
        return `\n        #lr-widget-container * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif; -webkit-font-smoothing: antialiased; letter-spacing: normal; word-spacing: normal; -webkit-tap-highlight-color: transparent; outline: none; }\n        #lr-chat-btn { position: fixed; bottom: 24px; right: 24px; height: 48px; width: 114px; padding: 0 18px 0 14px; background: ${c}; border-radius: 9999px; border: 1.5px solid ${d}; cursor: pointer; box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 10px rgba(184,134,11,0.18); display: inline-flex; align-items: center; gap: 9px; transition: width 0.4s cubic-bezier(0.25, 1, 0.5, 1), padding 0.4s cubic-bezier(0.25, 1, 0.5, 1), gap 0.4s cubic-bezier(0.25, 1, 0.5, 1), transform 0.35s cubic-bezier(0.25, 1, 0.5, 1), box-shadow 0.35s ease, opacity 0.3s ease; z-index: 999999; color: ${d}; animation: lr-premium-glow 4s ease-in-out infinite; user-select: none; -webkit-user-select: none; outline: none; perspective: 600px; transform-style: preserve-3d; transform-origin: center right; }
        @keyframes lr-btn-morph-cycle {
            0% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0); box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 10px rgba(184,134,11,0.18); border-color: ${d}; width: 114px; padding: 0 18px 0 14px; gap: 9px; }
            8% { transform: perspective(600px) rotateY(-18deg) rotateX(5deg) translateY(-2.5px) scale(1.015); box-shadow: 0 16px 36px rgba(0,0,0,0.45), 0 0 22px rgba(184,134,11,0.4); border-color: rgba(184, 134, 11, 0.95); width: 114px; padding: 0 18px 0 14px; gap: 9px; }
            14% { transform: perspective(600px) rotateY(4deg) rotateX(-1.5deg) translateY(-1px) scale(1.005); box-shadow: 0 12px 28px rgba(0,0,0,0.38), 0 0 14px rgba(184,134,11,0.25); width: 114px; padding: 0 18px 0 14px; gap: 9px; }
            20% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0) scale(1); box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 10px rgba(184,134,11,0.18); border-color: ${d}; width: 114px; padding: 0 18px 0 14px; gap: 9px; }
            42%, 66% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0) scale(1); box-shadow: 0 8px 24px rgba(0,0,0,0.32), 0 0 14px rgba(184,134,11,0.22); width: 48px; padding: 0 11.5px; gap: 0px; }
            90%, 100% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0) scale(1); box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 10px rgba(184,134,11,0.18); border-color: ${d}; width: 114px; padding: 0 18px 0 14px; gap: 9px; }
        }
        @keyframes lr-label-morph-cycle {
            0%, 20% { opacity: 1; max-width: 65px; transform: translateX(0); }
            26% { opacity: 0.6; }
            38%, 68% { opacity: 0; max-width: 0px; transform: translateX(-4px); }
            75% { opacity: 0; max-width: 35px; transform: translateX(-3px); }
            88%, 100% { opacity: 1; max-width: 65px; transform: translateX(0); }
        }
        #lr-chat-btn.lr-anim-flip-morph { animation: lr-btn-morph-cycle 4.2s cubic-bezier(0.4, 0, 0.2, 1) forwards !important; }
        #lr-chat-btn.lr-anim-flip-morph .lr-btn-label { animation: lr-label-morph-cycle 4.2s cubic-bezier(0.4, 0, 0.2, 1) forwards !important; }
        @property --lr-shine-angle { syntax: "<angle>"; initial-value: 0deg; inherits: false; }
        .lr-btn-shine { position: absolute; inset: -1.5px; border-radius: 9999px; padding: 2px; pointer-events: none; z-index: 4; background: conic-gradient(from var(--lr-shine-angle), transparent 0deg, transparent 285deg, rgba(184, 134, 11, 0.55) 315deg, #FFF8DC 340deg, rgba(218, 165, 32, 0.75) 352deg, transparent 360deg); -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0); -webkit-mask-composite: xor; mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0); mask-composite: exclude; animation: lr-shine-orbit 5s linear infinite, lr-shine-svg 5s ease-in-out infinite; }
        @keyframes lr-shine-orbit { 0% { --lr-shine-angle: 0deg; } 100% { --lr-shine-angle: 360deg; } }
        @keyframes lr-shine-svg { 0%, 10% { opacity: 0; } 15% { opacity: 1; } 75% { opacity: 1; } 85%, 100% { opacity: 0; } }
        @keyframes lr-shine-morph { 0%, 65.9% { opacity: 0; } 66%, 90% { opacity: 1; } 95%, 100% { opacity: 0; } }
        #lr-chat-btn.lr-anim-flip-morph .lr-btn-shine { animation: lr-shine-orbit 4.2s linear forwards, lr-shine-morph 4.2s cubic-bezier(0.4, 0, 0.2, 1) forwards !important; }
        @keyframes lr-premium-glow { 0%, 100% { box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 12px rgba(184,134,11,0.22), 0 0 0 0 rgba(184,134,11,0.28); } 50% { box-shadow: 0 10px 28px rgba(0,0,0,0.38), 0 0 22px rgba(184,134,11,0.38), 0 0 0 6px rgba(184,134,11,0); } }
        .lr-theme-light #lr-chat-btn { animation: none; box-shadow: 0 6px 18px rgba(140,110,30,0.22), 0 2px 6px rgba(0,0,0,0.10); border-color: #B8860B; }
        .lr-theme-light #lr-chat-btn:hover { box-shadow: 0 10px 28px rgba(140,110,30,0.30), 0 3px 8px rgba(0,0,0,0.12); }
        .lr-theme-dark #lr-chat-btn { animation: lr-premium-glow 4s ease-in-out infinite; }
        #lr-chat-btn:hover { transform: translateY(-2px) scale(1.02); animation: none !important; box-shadow: 0 12px 32px rgba(0,0,0,0.45), 0 0 24px rgba(184,134,11,0.35), 0 0 0 3px rgba(184,134,11,0.25); width: 114px !important; padding: 0 18px 0 14px !important; gap: 9px !important; }
        #lr-chat-btn:hover .lr-btn-label { animation: none !important; opacity: 1 !important; max-width: 65px !important; transform: none !important; }
        #lr-chat-btn:hover .lr-btn-icon-wrap { animation: none !important; transform: none !important; }
        #lr-chat-btn:active { transform: translateY(0) scale(0.97); }
        #lr-chat-btn.lr-hidden { opacity: 0; pointer-events: none; transform: scale(0.85) !important; animation: none; }
        .lr-btn-icon-wrap { position: relative; display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; flex-shrink: 0; color: ${d}; }
        .lr-btn-icon-wrap svg { width: 20px !important; height: 20px !important; display: block; }
        .lr-btn-status-dot { position: absolute; top: -2px; right: -3px; width: 8px; height: 8px; border-radius: 50%; border: 1.5px solid ${c}; z-index: 2; transition: background-color 0.4s ease, box-shadow 0.4s ease; }
        .lr-btn-status-dot.lr-online { background: #22c55e; box-shadow: 0 0 6px rgba(34,197,94,0.75); }
        .lr-btn-status-dot.lr-offline { background: #9ca3af; box-shadow: none; }
        .lr-btn-label { font-size: 14.5px; font-weight: 600; letter-spacing: -0.2px; color: #ffffff; white-space: nowrap; line-height: 1; overflow: hidden; display: inline-block; max-width: 65px; transition: opacity 0.35s cubic-bezier(0.25, 1, 0.5, 1), max-width 0.35s cubic-bezier(0.25, 1, 0.5, 1), transform 0.35s cubic-bezier(0.25, 1, 0.5, 1); }\n        \n        #lr-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,0.5); z-index: 999998; visibility: hidden; opacity: 0; transition: visibility 0.3s, opacity 0.3s ease; }\n        #lr-backdrop.lr-show { visibility: visible; opacity: 1; }\n\n        #lr-chat-window { position: fixed; bottom: 24px; right: 24px; width: 400px; height: 680px; max-height: calc(100vh - 48px); border-radius: 28px; display: flex; flex-direction: column; overflow: hidden; z-index: 999999; visibility: hidden; opacity: 0; transform: translateY(20px) scale(0.98); transition: visibility 0.3s, opacity 0.3s cubic-bezier(0.2, 0.8, 0.2, 1), transform 0.4s cubic-bezier(0.2, 0.8, 0.2, 1), background-color 0.4s ease, border-color 0.4s ease, box-shadow 0.4s ease; pointer-events: none; }\n        #lr-chat-window.lr-open { visibility: visible; opacity: 1; transform: translateY(0) scale(1); pointer-events: auto; }\n        \n        .lr-modal-overlay { position: absolute; inset: 0; background: rgba(0,0,0,0.4); backdrop-filter: blur(4px); z-index: 9999; display: flex; align-items: center; justify-content: center; opacity: 0; pointer-events: none; transition: opacity 0.3s ease; }\n        .lr-modal-overlay.lr-show { opacity: 1; pointer-events: auto; }\n        .lr-modal-card { background: white; border-radius: 20px; padding: 24px; width: 85%; max-width: 320px; text-align: center; box-shadow: 0 20px 40px rgba(0,0,0,0.2); transform: scale(0.95); transition: transform 0.3s ease; }\n        .lr-modal-overlay.lr-show .lr-modal-card { transform: scale(1); }\n        .lr-modal-title { font-size: 18px; font-weight: 700; margin-bottom: 8px; color: #1a1a1a; }\n        .lr-modal-text { font-size: 14px; color: #64748b; margin-bottom: 24px; line-height: 1.5; }\n        .lr-modal-actions { display: flex; gap: 12px; }\n        .lr-modal-btn { flex: 1; padding: 12px; border-radius: 12px; border: none; font-size: 14px; font-weight: 700; cursor: pointer; transition: all 0.2s; }\n        .lr-modal-btn-cancel { background: #f1f5f9; color: #1a1a1a; }\n        .lr-modal-btn-cancel:hover { background: #e2e8f0; }\n        .lr-modal-btn-confirm { background: #ef4444; color: white; }\n        .lr-modal-btn-confirm:hover { background: #dc2626; }\n\n        /* --- CONSENT SCREEN STYLES (CARD STYLE, DOES NOT COVER HEADER OR FOOTER) --- */\n        .lr-consent-screen { position: absolute; top: 72px; bottom: 32px; left: 0; right: 0; z-index: 50; display: none; flex-direction: column; justify-content: flex-end; align-items: center; padding: 16px; background: transparent !important; transition: opacity 0.3s ease, visibility 0.3s ease; pointer-events: auto; }\n        .lr-consent-box { background: #ffffff; border-radius: 20px; padding: 22px 20px; width: 100%; max-width: 360px; max-height: 100%; display: flex; flex-direction: column; box-shadow: 0 12px 36px rgba(0,0,0,0.08), 0 2px 8px rgba(184,134,11,0.06); border: 1px solid rgba(184,134,11,0.18); text-align: left; animation: lr-msgIn 0.3s ease-out; }\n        .lr-consent-title { font-size: 18px; font-weight: 700; margin-bottom: 10px; color: #18181b; letter-spacing: -0.2px; flex-shrink: 0; }\n        .lr-consent-badge { display: block; width: 100%; background: #FEF8EC; color: #92600A; border: 1px solid rgba(184, 134, 11, 0.25); padding: 7px 12px; border-radius: 10px; font-size: 12px; font-weight: 600; margin-bottom: 14px; box-sizing: border-box; text-align: left; flex-shrink: 0; }\n        .lr-consent-text { font-size: 13.5px; line-height: 1.55; color: #475569; margin: 0 0 18px 0; overflow-y: auto; -webkit-overflow-scrolling: touch; min-height: 0; }\n        .lr-consent-text strong { color: #1f2937; font-weight: 700; }\n        .lr-consent-btn { width: 100%; padding: 13px; border-radius: 12px; border: none; font-size: 15px; font-weight: 700; background: ${d}; color: white; cursor: pointer; transition: filter 0.2s, transform 0.1s, box-shadow 0.2s; margin-bottom: 10px; box-shadow: 0 4px 14px rgba(184,134,11, 0.28); flex-shrink: 0; }\n        .lr-consent-btn:hover { filter: brightness(0.96); transform: translateY(-1px); box-shadow: 0 6px 18px rgba(184,134,11, 0.34); }\n        .lr-consent-btn:active { transform: translateY(0); }\n        .lr-consent-terms-wrap { text-align: center; width: 100%; flex-shrink: 0; }\n        .lr-consent-link { color: ${d}; text-decoration: underline; text-underline-offset: 3px; text-decoration-thickness: 1px; font-size: 12px; font-weight: 500; opacity: 0.9; display: inline-block; padding: 4px 8px; }\n        .lr-consent-link:hover { opacity: 1; }\n\n        .lr-theme-light #lr-chat-window { background: #FCFAF8; border: 2px solid #E5E7EB; box-shadow: 0 32px 80px -16px rgba(0,0,0,0.15), 0 0 0 1px #E5E7EB; }\n        .lr-theme-light #lr-header { background: #1A1A1A; border-bottom: 1px solid rgba(255,255,255,0.1); }\n        .lr-theme-light .lr-header-title { color: #ffffff; }\n        .lr-theme-light .lr-header-status { color: rgba(255,255,255,0.7); }\n        .lr-theme-light #lr-reset, .lr-theme-light #lr-close, .lr-theme-light #lr-theme-toggle { color: rgba(255,255,255,0.7); }\n        .lr-theme-light #lr-reset:hover, .lr-theme-light #lr-close:hover, .lr-theme-light #lr-theme-toggle:hover { color: #ffffff; }\n        .lr-theme-light #lr-messages { background: #FCFAF8; }\n        .lr-theme-light .lr-system-msg { color: #94a3b8; }\n        .lr-theme-light .lr-msg.bot { background: #ffffff; color: #1a1a1a; border: 1px solid #E5E7EB; box-shadow: 0 2px 8px rgba(0,0,0,0.03); }\n        .lr-theme-light #lr-input-area { background: #ffffff; border-top: 2px solid #E5E7EB; }\n        .lr-theme-light #lr-input { background: #FCFAF8; border: 1px solid #E5E7EB; color: #1a1a1a; }\n        .lr-theme-light #lr-input::placeholder { color: #94a3b8; }\n        .lr-theme-light #lr-input:focus { border-color: ${d}; box-shadow: 0 0 0 3px rgba(184,134,11, 0.15); }\n        .lr-theme-light .lr-branding { background: #ffffff; color: #64748b; border-top: 1px solid #E5E7EB; }\n        .lr-theme-light .lr-action-chip { background: white; border: 1.5px solid ${d}; color: ${c}; box-shadow: 0 2px 4px rgba(0,0,0,0.02); }\n        .lr-theme-light .lr-action-chip:hover { background: rgba(184,134,11, 0.08); border-color: ${d}; color: #000; box-shadow: 0 4px 12px rgba(184,134,11, 0.15); }\n        .lr-theme-light .lr-action-chip.lr-action-chip-primary { background: ${d}; border-color: ${d}; color: white; font-weight: 600; box-shadow: 0 4px 14px rgba(184,134,11, 0.25); }\n        .lr-theme-light .lr-action-chip.lr-action-chip-primary:hover { background: ${d}; color: white; filter: brightness(0.95); box-shadow: 0 6px 18px rgba(184,134,11, 0.35); }\n        .lr-theme-light .lr-quick-tool-btn { background: #ffffff; border: 1px solid rgba(184,134,11,0.55); color: #1a1a1a; box-shadow: 0 1px 4px rgba(0,0,0,0.05); }\n        .lr-theme-light .lr-quick-tool-btn svg { color: ${d}; }\n        .lr-theme-light .lr-quick-tool-btn:hover { background: rgba(184,134,11,0.08); border-color: ${d}; color: #1a1a1a; box-shadow: 0 3px 10px rgba(184,134,11,0.14); }\n        .lr-theme-light .lr-fade-bottom { background: linear-gradient(to bottom, transparent, #FCFAF8) !important; }\n        .lr-theme-light .lr-price-card { background: #ffffff; border: 1px solid #E5E7EB; box-shadow: 0 2px 4px rgba(0,0,0,0.02); }\n        .lr-theme-light .lr-price-name { color: #1a1a1a; }\n        .lr-theme-light .lr-price-val { color: ${d}; }\n        .lr-theme-light .lr-step-card { background: #ffffff; border: 1px solid #E5E7EB; box-shadow: 0 4px 12px rgba(0,0,0,0.04); }\n        .lr-theme-light .lr-emergency-999-text { color: #b91c1c; border-top-color: rgba(239, 68, 68, 0.2); }\n        .lr-theme-light .lr-emergency-title { color: #dc2626; }\n        .lr-theme-light .lr-emergency-text { color: #334155; }\n        .lr-theme-light .lr-em-card-btn-sub { background: #f8fafc; color: #1e293b !important; border: 1px solid #cbd5e1; }\n        .lr-theme-light .lr-em-card-btn-sub:hover { background: #f1f5f9; border-color: #94a3b8; }\n        .lr-theme-light .lr-em-card-btn-999 { background: rgba(239, 68, 68, 0.08); color: #b91c1c !important; border: 1px solid rgba(239, 68, 68, 0.3); }\n        .lr-theme-light .lr-em-card-btn-999:hover { background: rgba(239, 68, 68, 0.14); }\n        .lr-theme-light .lr-step-title { color: #1a1a1a; }\n        .lr-theme-light .lr-step-input { background: #FCFAF8; border: 2px solid #E5E7EB; color: #1a1a1a; }\n        .lr-theme-light .lr-custom-select-trigger { background: #FCFAF8; border-color: #E5E7EB; color: #1a1a1a; }
        .lr-theme-light .lr-custom-select-trigger:hover { border-color: ${d}; }
        .lr-theme-light .lr-custom-select-label { color: #1a1a1a; }
        .lr-theme-light .lr-treatment-picker-menu { background: #ffffff; border: 1.5px solid rgba(184,134,11, 0.5); box-shadow: 0 14px 36px rgba(0,0,0,0.12), 0 2px 8px rgba(184,134,11, 0.15); }
        .lr-theme-light .lr-treatment-option { color: #1e293b; }
        .lr-theme-light .lr-treatment-option:hover { background: rgba(184,134,11, 0.08); color: #0f172a; }
        .lr-theme-light .lr-treatment-option.is-selected { background: rgba(184,134,11, 0.15); color: #0f172a; font-weight: 600; }\n        .lr-theme-light .lr-success-card { background: #ffffff; border: 2px solid ${d}; box-shadow: 0 8px 24px rgba(184,134,11, 0.15); }\n        .lr-theme-light .lr-success-title { color: #1a1a1a; }\n        .lr-theme-light .lr-success-text { color: #64748b; }\n        .lr-theme-light .lr-sources-summary { color: #999; }\n        .lr-theme-light .lr-sources-summary:hover { color: #333; }\n        .lr-theme-light .lr-sources-list { background: #ffffff; border: 1px solid #E5E7EB; box-shadow: 0 12px 32px rgba(0,0,0,0.1); }\n        .lr-theme-light .lr-sources-list a, .lr-theme-light .lr-sources-list span { color: #64748b; }\n        .lr-theme-light .lr-contact-btn { background: rgba(184,134,11,0.1); color: #b45309; border: 1px solid rgba(184,134,11,0.3); }\n        .lr-theme-light .lr-contact-btn:hover { background: rgba(184,134,11,0.2); transform: translateY(-1px); }\n        .lr-theme-light .lr-msg.bot .lr-timestamp { color: #94a3b8; }\n        .lr-theme-light .lr-msg.user .lr-timestamp { color: rgba(255,255,255,0.85); }\n        .lr-theme-light .lr-btn-prompt-no { border: 1px solid #E5E7EB; color: #64748b; }\n        .lr-theme-light .lr-btn-prompt-no:hover { background: #F1F5F9; }\n        .lr-theme-light .lr-error-text { color: #dc2626; }\n        .lr-theme-light .lr-review-row { border-bottom: 1px solid #E5E7EB; }\n        .lr-theme-light .lr-review-edit { color: ${d}; }\n        .lr-theme-light .lr-consent-screen { background: transparent; }\n\n        .lr-theme-dark #lr-chat-window { background: #121212; border: 1px solid rgba(255,255,255,0.08); box-shadow: 0 32px 80px -16px rgba(0,0,0,0.8), 0 0 0 1px ${d}40; }\n        .lr-theme-dark #lr-header { background: ${c}; color: ${d}; border-bottom: 1px solid rgba(255,255,255,0.1); }\n        .lr-theme-dark .lr-header-title { color: white; }\n        .lr-theme-dark .lr-header-status { color: rgba(255,255,255,0.7); }\n        .lr-theme-dark #lr-reset, .lr-theme-dark #lr-close, .lr-theme-dark #lr-theme-toggle { color: rgba(255,255,255,0.7); }\n        .lr-theme-dark #lr-reset:hover, .lr-theme-dark #lr-close:hover, .lr-theme-dark #lr-theme-toggle:hover { color: white; }\n        .lr-theme-dark #lr-messages { background: #121212; }\n        .lr-theme-dark .lr-system-msg { color: #64748b; }\n        .lr-theme-dark .lr-msg.bot { background: #1e1e1e; color: #f3f4f6; border: 1px solid rgba(255,255,255,0.06); }\n        .lr-theme-dark #lr-input-area { background: #121212; border-top: 1px solid rgba(255,255,255,0.05); }\n        .lr-theme-dark #lr-input { background: #1e1e1e; border: 1px solid rgba(184,134,11,0.3); color: #ffffff; }\n        .lr-theme-dark #lr-input::placeholder { color: #64748b; }\n        .lr-theme-dark #lr-input:focus { border-color: ${d}; box-shadow: 0 0 0 2px rgba(184,134,11,0.2); }\n        .lr-theme-dark .lr-branding { background: #121212; color: #8b95a5; border-top: 1px solid rgba(255,255,255,0.06); }\n        .lr-theme-dark .lr-action-chip { background: #1e1e1e; border: 1.5px solid rgba(184,134,11, 0.65); color: #ffffff; }\n        .lr-theme-dark .lr-action-chip:hover { background: rgba(184,134,11, 0.15); border-color: ${d}; color: #ffffff; box-shadow: 0 4px 14px rgba(0,0,0,0.3); }\n        .lr-theme-dark .lr-action-chip.lr-action-chip-primary { background: ${d}; color: #ffffff; border-color: ${d}; font-weight: 600; box-shadow: 0 4px 14px rgba(184,134,11, 0.25); }\n        .lr-theme-dark .lr-action-chip.lr-action-chip-primary:hover { filter: brightness(0.95); box-shadow: 0 6px 18px rgba(184,134,11, 0.35); }\n        .lr-theme-dark .lr-modal-card { background: #1e1e1e; }\n        .lr-theme-dark .lr-modal-title { color: #ffffff; }\n        .lr-theme-dark .lr-modal-text { color: #94a3b8; }\n        .lr-theme-dark .lr-modal-btn-cancel { background: rgba(255,255,255,0.1); color: #ffffff; }\n        .lr-theme-dark .lr-modal-btn-cancel:hover { background: rgba(255,255,255,0.15); }\n        .lr-theme-dark .lr-quick-tool-btn { background: #1a1a1a; border: 1px solid rgba(184,134,11,0.55); color: #ffffff; box-shadow: 0 2px 6px rgba(0,0,0,0.25); }\n        .lr-theme-dark .lr-quick-tool-btn svg { color: ${d}; }\n        .lr-theme-dark .lr-quick-tool-btn:hover { background: rgba(184,134,11,0.14); border-color: ${d}; color: #ffffff; box-shadow: 0 4px 12px rgba(184,134,11,0.18); }\n        .lr-theme-dark .lr-fade-bottom { background: linear-gradient(to bottom, transparent, #121212) !important; }\n        .lr-theme-dark .lr-price-card { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); }\n        .lr-theme-dark .lr-price-name { color: #e2e8f0; }\n        .lr-theme-dark .lr-price-val { color: ${d}; }\n        .lr-theme-dark .lr-step-card { background: #1e1e1e; border: 1px solid rgba(255,255,255,0.1); }\n        .lr-theme-dark .lr-emergency-999-text { color: #fca5a5; border-top-color: rgba(239, 68, 68, 0.25); }\n        .lr-theme-dark .lr-emergency-title { color: #f87171; }\n        .lr-theme-dark .lr-emergency-text { color: #e2e8f0; }\n        .lr-theme-dark .lr-em-card-btn-sub { background: rgba(255, 255, 255, 0.06); color: #f3f4f6 !important; border: 1px solid rgba(255, 255, 255, 0.14); }\n        .lr-theme-dark .lr-em-card-btn-sub:hover { background: rgba(255, 255, 255, 0.12); border-color: rgba(255, 255, 255, 0.24); }\n        .lr-theme-dark .lr-em-card-btn-999 { background: rgba(239, 68, 68, 0.12); color: #fca5a5 !important; border: 1px solid rgba(239, 68, 68, 0.35); }\n        .lr-theme-dark .lr-em-card-btn-999:hover { background: rgba(239, 68, 68, 0.22); }\n        .lr-theme-dark .lr-step-title { color: #f3f4f6; }\n        .lr-theme-dark .lr-step-input { background: #121212; border: 2px solid rgba(255,255,255,0.1); color: white; }\n        .lr-theme-dark .lr-custom-select-trigger { background: #121212; border-color: rgba(255,255,255,0.1); color: #ffffff; }
        .lr-theme-dark .lr-custom-select-trigger:hover { border-color: ${d}; }
        .lr-theme-dark .lr-custom-select-label { color: #ffffff; }
        .lr-theme-dark .lr-treatment-picker-menu { background: #181818; border: 1.5px solid rgba(184,134,11, 0.4); box-shadow: 0 16px 40px rgba(0,0,0,0.65), 0 0 12px rgba(184,134,11, 0.15); }
        .lr-theme-dark .lr-treatment-option { color: #f1f5f9; }
        .lr-theme-dark .lr-treatment-option:hover { background: rgba(184,134,11, 0.12); color: #ffffff; }
        .lr-theme-dark .lr-treatment-option.is-selected { background: rgba(184,134,11, 0.2); color: #ffffff; font-weight: 600; }\n        .lr-theme-dark .lr-success-card { background: #1e1e1e; border: 2px solid ${d}; }\n        .lr-theme-dark .lr-success-title { color: #ffffff; }\n        .lr-theme-dark .lr-success-text { color: #cbd5e1; }\n        .lr-theme-dark .lr-sources-summary { color: #64748b; }\n        .lr-theme-dark .lr-sources-summary:hover { color: #cbd5e1; }\n        .lr-theme-dark .lr-sources-list { background: #1e1e1e; border: 1px solid rgba(255,255,255,0.1); }\n        .lr-theme-dark .lr-sources-list a, .lr-theme-dark .lr-sources-list span { color: #94a3b8; }\n        .lr-theme-dark .lr-contact-btn { background: rgba(184,134,11,0.15); color: #D4B578; border: 1px solid rgba(184,134,11,0.4); }\n        .lr-theme-dark .lr-contact-btn:hover { background: rgba(184,134,11,0.25); }\n        .lr-theme-dark .lr-msg.bot .lr-timestamp { color: #64748b; }\n        .lr-theme-dark .lr-msg.user .lr-timestamp { color: rgba(255,255,255,0.6); }\n        .lr-theme-dark .lr-btn-prompt-no { border: 1px solid rgba(255,255,255,0.2); color: #cbd5e1; }\n        .lr-theme-dark .lr-btn-prompt-no:hover { background: rgba(255,255,255,0.1); }\n        .lr-theme-dark .lr-error-text { color: #f87171; }\n        .lr-theme-dark .lr-review-row { border-bottom: 1px solid rgba(255,255,255,0.1); }\n        .lr-theme-dark .lr-review-edit { color: #D4B578; }\n        .lr-theme-dark .lr-consent-screen { background: transparent; }\n        .lr-theme-dark .lr-consent-box { background: #1a1a1a; border-color: rgba(184,134,11,0.22); box-shadow: 0 16px 44px rgba(0,0,0,0.55), 0 0 0 1px rgba(255,255,255,0.04); }\n        .lr-theme-dark .lr-consent-title { color: #ffffff; }\n        .lr-theme-dark .lr-consent-badge { background: rgba(184,134,11,0.14); color: #D4B578; border-color: rgba(184,134,11,0.28); }\n        .lr-theme-dark .lr-consent-text { color: #cbd5e1; }\n        .lr-theme-dark .lr-consent-text strong { color: #ffffff; }\n        .lr-theme-dark .lr-consent-link { color: #D4B578; }\n\n        #lr-header { padding: 16px 20px; display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-shrink: 0; transition: background-color 0.4s ease, border-color 0.4s ease; }\n        .lr-header-left { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }\n        .lr-logo { width: 40px; height: 40px; flex-shrink: 0; background: ${d}; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-size: 18px; font-weight: bold; box-shadow: 0 4px 12px rgba(0,0,0,0.15); }\n        .lr-header-text { display: flex; flex-direction: column; min-width: 0; flex: 1; }\n        .lr-header-title { font-size: 16px; font-weight: 700; letter-spacing: -0.3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; transition: color 0.4s ease; }\n        .lr-header-status { display: flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 500; margin-top: 2px; white-space: nowrap; min-width: 0; transition: color 0.4s ease; }\n        .lr-status-text { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }\n        .lr-status-dot { width: 8px; height: 8px; flex-shrink: 0; border-radius: 50%; background: ${D()?"#22c55e":"#ef4444"}; box-shadow: 0 0 8px ${D()?"#22c55e":"#ef4444"}; }\n        .lr-header-actions { display: flex; gap: 12px; align-items: center; flex-shrink: 0; }\n        #lr-reset, #lr-close, #lr-theme-toggle { background: none; border: none; cursor: pointer; padding: 0; display: flex; align-items: center; justify-content: center; transition: opacity 0.2s, transform 0.2s, color 0.2s; }\n        #lr-reset:hover, #lr-close:hover, #lr-theme-toggle:hover { opacity: 1; transform: scale(1.05); }\n        \n        #lr-messages { position: relative; flex: 1; padding: 20px; overflow-y: auto; overflow-x: hidden; display: flex; flex-direction: column; gap: 12px; scrollbar-width: thin; scrollbar-color: rgba(0,0,0,0.1) transparent; overflow-anchor: none; padding-bottom: 60px; transition: background-color 0.4s ease; overscroll-behavior: contain; }\n        #lr-messages::-webkit-scrollbar { width: 4px; }\n        #lr-messages::-webkit-scrollbar-track { background: transparent; }\n        #lr-messages::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.1); border-radius: 10px; }\n        .lr-spacer { flex-grow: 1; min-height: 20px; pointer-events: none; }\n        .lr-msg-row { display: flex; align-items: flex-end; gap: 8px; width: 100%; animation: lr-msgIn 0.4s cubic-bezier(0.2, 0.8, 0.2, 1); }\n        .lr-msg-row.user { justify-content: flex-end; }\n        .lr-msg-row.bot { justify-content: flex-start; }\n        .lr-system-msg-row { display: flex; justify-content: center; width: 100%; margin: 4px 0; }\n        .lr-system-msg { background: transparent; font-size: 11px; font-weight: 500; text-align: center; width: 100%; line-height: 1.4; transition: color 0.4s ease; }\n        .lr-msg { position: relative; max-width: 85%; padding: 10px 14px; border-radius: 16px; font-size: 14px; line-height: 1.5; word-wrap: break-word; animation: lr-msgIn 0.3s ease-out; display: block; width: fit-content; transition: background-color 0.4s ease, border-color 0.4s ease, color 0.4s ease; }\n        .lr-msg.lr-has-table { max-width: 100%; width: 100%; }\n        @keyframes lr-msgIn { from { opacity: 0; transform: translateY(8px) scale(0.98); } to { opacity: 1; transform: translateY(0) scale(1); } }\n        .lr-msg.user { background: linear-gradient(135deg, ${d} 0%, #D4B578 100%); color: white; border-bottom-right-radius: 4px; box-shadow: 0 4px 16px rgba(184,134,11, 0.3); }\n        .lr-msg.bot { border-bottom-left-radius: 4px; }\n        .lr-msg-text { word-wrap: break-word; }\n        .lr-msg.bot ul { margin: 6px 0; padding-left: 16px; }\n        .lr-msg.bot li { margin: 0 0 4px 0; line-height: 1.5; }\n        .lr-msg a { color: ${d}; text-decoration: underline; word-break: break-word; font-weight: 600; }\n        .lr-theme-dark .lr-msg.bot a { color: #D4B578; }\n        .lr-pad { display: inline-block; width: 56px; height: 1px; }\n        .lr-pad.lr-has-src { width: 108px; }\n        .lr-msg-footer { position: absolute; right: 12px; bottom: 7px; display: flex; align-items: center; gap: 8px; line-height: 1; margin: 0; width: auto; z-index: 10; }\n        .lr-timestamp { font-size: 9px; flex-shrink: 0; font-weight: 500; }\n        .lr-table-container { width: 100%; overflow-x: auto; margin: 10px 0; border-radius: 8px; border: 1px solid #E5E7EB; }\n        .lr-theme-dark .lr-table-container { border-color: rgba(255,255,255,0.1); }\n        .lr-table { width: 100%; border-collapse: collapse; font-size: 12px; }\n        .lr-table th { background: #f8fafc; padding: 10px 12px; text-align: left; border-bottom: 2px solid #E5E7EB; white-space: nowrap; font-weight: 600; color: #475569; }\n        .lr-theme-dark .lr-table th { background: rgba(255,255,255,0.05); border-bottom-color: rgba(255,255,255,0.1); color: #e2e8f0; }\n        .lr-table td { padding: 10px 12px; border-bottom: 1px solid #f1f5f9; }\n        .lr-theme-dark .lr-table td { border-bottom-color: rgba(255,255,255,0.05); }\n        .lr-table tr:last-child td { border-bottom: none; }\n        .lr-table tr:nth-child(even) { background: #f8fafc; }\n        .lr-theme-dark .lr-table tr:nth-child(even) { background: rgba(255,255,255,0.02); }\n        @media (max-width: 480px) {\n            .lr-table-container { border: none; overflow-x: visible; }\n            .lr-table, .lr-table thead, .lr-table tbody, .lr-table th, .lr-table td, .lr-table tr { display: block; }\n            .lr-table thead tr { position: absolute; top: -9999px; left: -9999px; }\n            .lr-table tr { border: 1px solid #E5E7EB; margin-bottom: 12px; border-radius: 10px; background: #fff; padding: 4px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.02); }\n            .lr-table tr:nth-child(even) { background: #fff; }\n            .lr-table td { border: none; border-bottom: 1px solid #f1f5f9; position: relative; padding: 10px 12px 10px 45%; text-align: right; font-size: 13px; }\n            .lr-table td:last-child { border-bottom: none; }\n            .lr-table td:before { content: attr(data-label); position: absolute; left: 12px; width: 40%; padding-right: 10px; white-space: normal; text-align: left; font-weight: 600; color: #64748b; }\n            .lr-theme-dark .lr-table tr { background: #1e1e1e; border-color: rgba(255,255,255,0.1); }\n            .lr-theme-dark .lr-table td { border-bottom-color: rgba(255,255,255,0.05); }\n            .lr-theme-dark .lr-table td:before { color: #94a3b8; }\n        }\n        .lr-contact-actions { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }\n        .lr-contact-btn { display: inline-flex; align-items: center; justify-content: center; padding: 8px 14px; border-radius: 8px; text-decoration: none; font-size: 13px; font-weight: 600; transition: all 0.2s; cursor: pointer; gap: 6px; }\n        \n        .lr-price-card { display: flex; justify-content: space-between; align-items: center; border-radius: 8px; padding: 8px 10px; margin: 6px 0; box-shadow: 0 1px 4px rgba(0,0,0,0.02); transition: background-color 0.4s ease, border-color 0.4s ease; gap: 10px; }\n        .lr-price-name { font-weight: 600; font-size: 13px; flex: 1; transition: color 0.4s ease; white-space: normal; word-break: break-word; line-height: 1.3; }\n        .lr-price-val { font-weight: 700; color: ${d}; font-size: 13px; white-space: nowrap; flex-shrink: 0; }\n        .lr-stream-price { font-weight: 700; color: ${d}; }\n        .lr-stream-bullet { display: inline-block; width: 4px; height: 4px; background-color: currentColor; border-radius: 50%; margin-right: 8px; margin-bottom: 2px; vertical-align: middle; opacity: 0.7; }\n        .lr-progress-container { width: 100%; height: 4px; background: rgba(0,0,0,0.1); border-radius: 2px; margin-bottom: 16px; overflow: hidden; }\n        .lr-progress-fill { height: 100%; background: ${d}; border-radius: 2px; transition: width 0.4s ease; }\n\n        #lr-lead-step-card { margin-top: 16px; }\n\n        \n        .lr-choice-grid { display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 12px; }\n        .lr-choice-chip { flex: 1 1 calc(50% - 7px); padding: 9px 8px; border-radius: 10px; border: 1.5px solid rgba(184,134,11, 0.35); background: transparent; color: inherit; font-size: 12px; font-weight: 600; cursor: pointer; transition: all 0.18s ease; display: inline-flex; align-items: center; justify-content: center; gap: 6px; font-family: inherit; user-select: none; }\n        .lr-choice-chip:hover { border-color: ${d}; background: rgba(184,134,11, 0.1); }\n        .lr-choice-chip.is-selected { border-color: ${d} !important; background: ${d} !important; color: #141414 !important; font-weight: 700; box-shadow: 0 2px 8px rgba(184,134,11, 0.3); }\n        .lr-custom-select-wrap { position: relative; width: 100%; margin-bottom: 12px; }
        .lr-custom-select-trigger { display: flex; align-items: center; justify-content: space-between; width: 100%; margin-bottom: 0 !important; cursor: pointer; text-align: left; user-select: none; -webkit-user-select: none; padding: 12px 14px; box-sizing: border-box; font-weight: 500; font-family: inherit; font-size: 14px; transition: border-color 0.2s, box-shadow 0.2s; }
        .lr-custom-select-trigger:hover { border-color: ${d}; }
        .lr-custom-select-trigger.is-open { border-color: ${d} !important; box-shadow: 0 0 0 3px rgba(184,134,11, 0.2) !important; }
        .lr-custom-select-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; opacity: 0.65; font-weight: 500; transition: opacity 0.2s, color 0.2s; }
        .lr-custom-select-label.has-value { opacity: 1; font-weight: 600; }
        .lr-custom-select-arrow { width: 16px; height: 16px; stroke-width: 2.2; flex-shrink: 0; margin-left: 8px; color: ${d}; transition: transform 0.25s cubic-bezier(0.2, 0.8, 0.2, 1); }
        .lr-custom-select-trigger.is-open .lr-custom-select-arrow { transform: rotate(180deg); }
        .lr-treatment-backdrop { display: none; }
        .lr-picker-handle { display: none; }
        .lr-picker-header { display: none; }
        .lr-treatment-picker-menu { position: absolute; top: calc(100% + 6px); left: 0; right: 0; border-radius: 14px; padding: 6px; display: none; flex-direction: column; gap: 3px; z-index: 1000; box-sizing: border-box; animation: lr-dropdownIn 0.2s cubic-bezier(0.16, 1, 0.3, 1); max-height: 240px; overflow-y: auto; scrollbar-width: thin; }
        @keyframes lr-dropdownIn { from { opacity: 0; transform: translateY(-6px) scale(0.98); } to { opacity: 1; transform: translateY(0) scale(1); } }
        .lr-treatment-picker-menu.is-open { display: flex; }
        .lr-treatment-options-list { display: flex; flex-direction: column; gap: 3px; width: 100%; }
        .lr-treatment-option { display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 10px 14px; border-radius: 9px; border: none; background: transparent; cursor: pointer; font-size: 13.5px; font-family: inherit; text-align: left; transition: all 0.15s ease; box-sizing: border-box; user-select: none; }
        .lr-treatment-option-name { flex: 1; line-height: 1.3; }
        .lr-treatment-check { display: flex; align-items: center; justify-content: center; width: 18px; height: 18px; color: ${d}; opacity: 0; transform: scale(0.6); transition: all 0.18s cubic-bezier(0.2, 0.8, 0.2, 1); flex-shrink: 0; margin-left: 8px; }
        .lr-treatment-option.is-selected .lr-treatment-check { opacity: 1; transform: scale(1); }\n        .lr-dot-red { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #ef4444; box-shadow: 0 0 6px rgba(239, 68, 68, 0.6); flex-shrink: 0; }\n        .lr-dot-amber { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #f59e0b; box-shadow: 0 0 6px rgba(245, 158, 11, 0.6); flex-shrink: 0; }\n        .lr-dot-green { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10b981; box-shadow: 0 0 6px rgba(16, 185, 129, 0.6); flex-shrink: 0; }\n        .lr-dot-grey { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #9ca3af; flex-shrink: 0; }\n        .lr-emergency-box { margin-top: 10px; margin-bottom: 12px; padding: 12px 14px; border-radius: 12px; background: rgba(239, 68, 68, 0.08); border: 1.5px solid rgba(239, 68, 68, 0.35); text-align: left; }\n        .lr-msg.bot.lr-msg-emergency { width: 100%; max-width: 88%; padding: 12px 14px 10px 14px; border-color: rgba(239, 68, 68, 0.32); }\n        .lr-msg.bot.lr-msg-emergency .lr-msg-footer { position: static; justify-content: flex-end; margin-top: 8px; }\n        .lr-emergency-card { display: flex; flex-direction: column; width: 100%; }\n        .lr-emergency-title { display: flex; align-items: center; gap: 6px; font-size: 12.5px; font-weight: 700; letter-spacing: 0.01em; margin-bottom: 6px; line-height: 1.2; }\n        .lr-emergency-text { font-size: 13px; line-height: 1.48; margin-bottom: 12px; }\n        .lr-emergency-buttons { display: flex; flex-direction: column; gap: 8px; width: 100%; }\n        .lr-emergency-sub-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; width: 100%; }\n        .lr-em-card-btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; border-radius: 10px; text-decoration: none !important; text-align: center; cursor: pointer; transition: all 0.18s ease; line-height: 1.2; white-space: nowrap; min-width: 0; box-sizing: border-box; }\n        .lr-em-card-btn:hover { transform: translateY(-1px); text-decoration: none !important; }\n        .lr-em-card-btn:active { transform: translateY(0); }\n        .lr-em-card-btn-main { width: 100%; padding: 10px 14px; font-size: 13.5px; font-weight: 700; background: ${d}; color: #141414 !important; border: 1px solid rgba(255, 255, 255, 0.12); box-shadow: 0 2px 10px rgba(192, 160, 96, 0.25); }\n        .lr-em-card-btn-main:hover { filter: brightness(1.06); box-shadow: 0 4px 14px rgba(192, 160, 96, 0.35); }\n        .lr-em-card-btn-sub, .lr-em-card-btn-999 { padding: 8px 10px; font-size: 12.5px; font-weight: 600; border-radius: 9px; }\n        .lr-emergency-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 10px 0; }\n        .lr-emergency-actions a, .lr-emergency-btn { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 9px 8px; background: #dc2626; color: #ffffff !important; border-radius: 9px; text-decoration: none !important; text-align: center; box-shadow: 0 2px 6px rgba(220, 38, 38, 0.3); transition: all 0.2s ease; cursor: pointer; border: 1px solid rgba(255, 255, 255, 0.15); min-width: 0; }\n        .lr-emergency-actions a:hover, .lr-emergency-btn:hover { background: #b91c1c; box-shadow: 0 3px 8px rgba(220, 38, 38, 0.4); transform: translateY(-1px); text-decoration: none !important; }\n        .lr-emergency-actions a:active, .lr-emergency-btn:active { transform: translateY(0); }\n        .lr-em-btn-top { display: inline-flex; align-items: center; justify-content: center; gap: 5px; font-size: 12px; font-weight: 700; line-height: 1.2; white-space: nowrap; color: #ffffff; }\n        .lr-em-btn-top svg { width: 14px; height: 14px; flex-shrink: 0; }\n        .lr-em-btn-sub { font-size: 11px; font-weight: 600; opacity: 0.92; margin-top: 3px; line-height: 1.2; white-space: nowrap; letter-spacing: 0.2px; color: #ffffff; }\n        .lr-emergency-999-text { font-size: 11px; color: #fca5a5; font-weight: 500; line-height: 1.45; margin-top: 10px; padding-top: 8px; border-top: 1px solid rgba(239, 68, 68, 0.22); display: flex; align-items: flex-start; gap: 6px; }\n        .lr-emergency-999-icon { width: 13px; height: 13px; flex-shrink: 0; margin-top: 1.5px; opacity: 0.85; }.lr-step-card { border: 1px solid; border-radius: 16px; padding: 16px; width: 100%; box-shadow: 0 8px 24px rgba(0,0,0,0.04); transition: background-color 0.4s ease, border-color 0.4s ease; }\n        .lr-step-title { font-size: 14px; font-weight: 700; margin-bottom: 12px; transition: color 0.4s ease; }\n        .lr-step-input { width: 100%; padding: 12px; border: 2px solid; border-radius: 10px; font-size: 14px; margin-bottom: 12px; font-family: inherit; outline: none; transition: all 0.2s; }\n        .lr-step-input:focus { border-color: ${d}; box-shadow: 0 0 0 4px rgba(184,134,11, 0.15); }\n        .lr-step-actions { display: flex; gap: 8px; }\n        .lr-step-btn { flex: 1; padding: 10px; border-radius: 10px; border: none; font-size: 13px; font-weight: 700; cursor: pointer; transition: all 0.2s; }\n        .lr-btn-next { background: ${d}; color: white; }\n        .lr-btn-next:hover { filter: brightness(0.95); }\n        .lr-btn-skip { background: #f1f5f9; color: #475569; }\n        .lr-success-card { border: 2px solid ${d}; border-radius: 16px; padding: 20px; text-align: center; width: 100%; box-shadow: 0 8px 24px rgba(184,134,11, 0.1); animation: lr-popIn 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275); transition: background-color 0.4s ease; }\n        .lr-success-icon { width: 48px; height: 48px; background: ${d}; color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin: 0 auto 12px auto; }\n        .lr-success-title { font-size: 16px; font-weight: 800; margin-bottom: 6px; transition: color 0.4s ease; }\n        .lr-success-text { font-size: 13px; line-height: 1.5; transition: color 0.4s ease; }\n        .lr-skeleton-inner { display: flex; flex-direction: column; gap: 8px; width: 100%; min-width: 140px; padding: 2px 0; }\n        .lr-skeleton-line { height: 10px; border-radius: 5px; position: relative; overflow: hidden; }\n        .lr-skeleton-line:nth-child(1) { width: 100%; }\n        .lr-skeleton-line:nth-child(2) { width: 85%; }\n        .lr-skeleton-line:nth-child(3) { width: 60%; }\n        .lr-theme-light .lr-skeleton-line { background: #e2e8f0; }\n        .lr-theme-light .lr-skeleton-line::after { content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.9), transparent); animation: lr-shimmer 2s infinite; }\n        .lr-theme-dark .lr-skeleton-line { background: #2a2a2a; }\n        .lr-theme-dark .lr-skeleton-line::after { content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.08), transparent); animation: lr-shimmer 2s infinite; }\n        @keyframes lr-shimmer { 0% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }\n        .lr-agentic-status { font-size: 13px; font-weight: 500; margin-bottom: 4px; display: flex; align-items: center; gap: 6px; animation: lr-fadeIn 0.3s ease-out; }\n        .lr-theme-light .lr-agentic-status { color: #64748b; }\n        .lr-theme-dark .lr-agentic-status { color: #94a3b8; }\n        .lr-theme-light .lr-agentic-status svg { color: ${d}; }\n        .lr-theme-dark .lr-agentic-status svg { color: ${d}; }\n        @keyframes lr-fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }\n        \n        .lr-stream-text { } \n        \n        .lr-sources-details { position: relative; }\n        .lr-sources-summary { background: none; border: none; padding: 0; margin: 0; font-size: 10px; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 4px; list-style: none; outline: none; user-select: none; transition: color 0.4s ease; }\n        .lr-sources-summary::-webkit-details-marker { display: none; }\n        .lr-source-arrow { transition: transform 0.25s ease; width: 10px; height: 10px; }\n        .lr-sources-details[open] .lr-source-arrow { transform: rotate(180deg); }\n        .lr-sources-list { position: absolute; bottom: 100%; right: 0; margin-bottom: 6px; border: 1px solid; padding: 10px; border-radius: 10px; box-shadow: 0 12px 32px rgba(0,0,0,0.15); width: 220px; z-index: 99; animation: lr-msgIn 0.2s ease-out; transition: background-color 0.4s ease, border-color 0.4s ease; }\n        .lr-sources-list a, .lr-sources-list span { font-size: 10px; text-decoration: none; display: block; margin-bottom: 6px; line-height: 1.4; word-wrap: break-word; white-space: normal; transition: color 0.4s ease; }\n        .lr-sources-list a:last-child, .lr-sources-list span:last-child { margin-bottom: 0; }\n        .lr-quick-actions { display: flex; flex-direction: column; align-items: stretch; gap: 9px; margin-top: 12px; padding-left: 0; box-sizing: border-box; width: 100%; }\n        .lr-action-chip { width: 100%; min-width: 0; box-sizing: border-box; padding: 11px 18px; border-radius: 9999px; font-size: 13.5px; font-weight: 600; cursor: pointer; transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); display: flex; align-items: center; justify-content: center; gap: 9px; text-align: center; line-height: 1.2; }\n        .lr-action-chip svg { width: 15px; height: 15px; stroke-width: 2.2; stroke: currentColor; flex-shrink: 0; display: block; }\n        .lr-action-chip:hover { transform: translateY(-1.5px); }\n        .lr-action-chip:active { transform: translateY(0); }\n        #lr-input-area { padding: 10px 16px 12px 16px; display: flex; flex-direction: column; align-items: stretch; gap: 0; z-index: 20; position: relative; transition: background-color 0.4s ease, border-top-color 0.4s ease; }\n        .lr-input-row { display: flex; align-items: flex-end; gap: 8px; width: 100%; }\n        #lr-quick-tools { display: flex; align-items: center; gap: 8px; width: 100%; margin-bottom: 8px; }\n        @keyframes lr-gold-icon-ring {\n            0%, 100% { box-shadow: 0 0 0 2px rgba(184,134,11, 0.38), 0 0 10px rgba(184,134,11, 0.22); border-color: rgba(184,134,11, 0.7); }\n            50% { box-shadow: 0 0 0 3.5px rgba(184,134,11, 0.58), 0 0 18px rgba(184,134,11, 0.45); border-color: rgba(184,134,11, 0.95); }\n        }\n        .lr-quick-tool-btn { flex: 1 1 0; min-width: 0; height: 32px; padding: 0 12px; border-radius: 9999px; border: 1px solid rgba(184,134,11,0.55); display: inline-flex; align-items: center; justify-content: center; gap: 6px; font-family: inherit; font-size: 12.5px; font-weight: 600; letter-spacing: -0.1px; line-height: 1; white-space: nowrap; cursor: pointer; text-decoration: none; transition: transform 0.2s cubic-bezier(0.2, 0.8, 0.2, 1), background-color 0.25s ease, border-color 0.25s ease, color 0.25s ease, box-shadow 0.25s ease; user-select: none; -webkit-user-select: none; }\n        .lr-quick-tool-btn svg { width: 14px !important; height: 14px !important; flex-shrink: 0; stroke: currentColor; }\n        .lr-quick-tool-btn span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }\n        .lr-quick-tool-btn:hover { transform: translateY(-1px); }\n        .lr-quick-tool-btn:active { transform: translateY(0) scale(0.98); }\n        #btn-book-visit.lr-details-prompt { animation: lr-gold-icon-ring 2.8s ease-in-out infinite; border-color: rgba(184,134,11, 0.85) !important; }\n        #btn-book-visit.lr-details-prompt:hover { animation: none !important; }\n        #lr-input { flex: 1; min-width: 0; padding: 8px 14px; border-radius: 20px; outline: none; font-size: 14px; transition: all 0.2s; font-family: inherit; line-height: 1.5; max-height: 120px; min-height: 38px; overflow-y: auto; resize: none; scrollbar-width: none; }\n        #lr-input::-webkit-scrollbar { display: none; }\n        #lr-input::placeholder { transition: opacity 0.35s ease, color 0.35s ease; text-overflow: ellipsis; white-space: nowrap; overflow: hidden; }\n        #lr-input.lr-hint-fade::placeholder { opacity: 0; }\n        @keyframes lr-soft-gold-pulse { 0%, 100% { box-shadow: 0 0 0 1.5px rgba(184,134,11, 0.35), 0 0 10px rgba(184,134,11, 0.2); border-color: rgba(184,134,11, 0.6); } 50% { box-shadow: 0 0 0 2.5px rgba(184,134,11, 0.55), 0 0 16px rgba(184,134,11, 0.35); border-color: rgba(184,134,11, 0.85); } }\n        #lr-input.lr-input-glow { animation: lr-soft-gold-pulse 3s ease-in-out infinite; border-color: rgba(184,134,11, 0.65) !important; }\n        .lr-theme-light #lr-input.lr-input-glow { background: #FFFDF9; }\n        .lr-theme-dark #lr-input.lr-input-glow { background: #23201a; }\n        #lr-send { background: ${d}; color: white; border: none; border-radius: 50%; width: 38px; height: 38px; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; margin-bottom: 2px; transition: transform 0.2s, opacity 0.2s; box-shadow: 0 4px 12px rgba(184,134,11, 0.3); }\n        #lr-send:hover { transform: scale(1.05); }\n        #lr-send:active { transform: scale(0.95); }\n        #lr-send:disabled { opacity: 0.45 !important; cursor: not-allowed !important; transform: none !important; box-shadow: none !important; pointer-events: none !important; }
        #lr-input.lr-disabled-state, #lr-input:disabled { cursor: not-allowed !important; user-select: none; transition: background-color 0.3s ease, border-color 0.3s ease, color 0.3s ease; }
        .lr-theme-light #lr-input.lr-disabled-state, .lr-theme-light #lr-input:disabled { background: #f8fafc !important; border-color: #e2e8f0 !important; color: #94a3b8 !important; }
        .lr-theme-light #lr-input.lr-disabled-state::placeholder, .lr-theme-light #lr-input:disabled::placeholder { color: #94a3b8 !important; opacity: 0.9; }
        .lr-theme-dark #lr-input.lr-disabled-state, .lr-theme-dark #lr-input:disabled { background: rgba(255, 255, 255, 0.04) !important; border-color: rgba(184,134,11, 0.25) !important; color: #64748b !important; }
        .lr-theme-dark #lr-input.lr-disabled-state::placeholder, .lr-theme-dark #lr-input:disabled::placeholder { color: #64748b !important; opacity: 0.9; }
        .lr-limit-msg { border-left: 3px solid ${d} !important; }
        .lr-msg.lr-welcome-msg { padding: 9px 13px 18px 13px !important; font-size: 13.5px !important; line-height: 1.42 !important; max-width: 82% !important; display: inline-block !important; width: auto !important; }
        .lr-msg.lr-welcome-msg .lr-msg-footer { bottom: 5px !important; right: 10px !important; }
        .lr-msg.lr-welcome-msg .lr-timestamp { font-size: 8.5px !important; opacity: 0.85; }\n        .lr-branding { font-size: 10px; padding: 7px 12px 9px 12px; letter-spacing: 0.01em; border-top: 1px solid; text-align: center; font-weight: 500; z-index: 20; position: relative; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; line-height: 1.35; flex-shrink: 0; transition: background-color 0.4s ease, color 0.4s ease, border-top-color 0.4s ease; }\n        .lr-warning-text { font-weight: 500; white-space: nowrap; }\n        .lr-fade-bottom { position: absolute; bottom: 0; left: 0; width: 100%; height: 60px; pointer-events: none; z-index: 15; transition: background 0.4s ease; }\n\n        /* ✨ Dynamic Suggestions Styles (Fixed Layout) */\n        .lr-suggestions-container { display: flex; flex-direction: column; align-items: flex-start; gap: 6px; margin-top: 14px; animation: lr-fadeIn 0.5s ease-out; }\n        .lr-suggestion-btn { background: none; border: none; padding: 6px 0; color: ${d}; font-size: 13px; font-weight: 600; cursor: pointer; display: flex; align-items: flex-start; gap: 6px; text-align: left; line-height: 1.4; transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); outline: none; }\n        .lr-suggestion-btn:hover { transform: translateX(4px); filter: brightness(1.2); }\n        .lr-suggestion-btn svg { width: 14px; height: 14px; opacity: 0.8; flex-shrink: 0; margin-top: 2px; }\n\n        .lr-booking-prompt { margin-top: 10px; padding-top: 10px; border-top: 1px solid rgba(128,128,128,0.15); animation: lr-fadeIn 0.4s ease-out; padding-bottom: 14px; }\n        .lr-booking-text { font-size: 13px; font-weight: 500; margin-bottom: 10px; }\n        .lr-booking-actions { display: flex; gap: 8px; }\n        .lr-btn-prompt-yes { flex: 1; background: ${d}; color: white; border: none; padding: 8px; border-radius: 8px; font-size: 13px; font-weight: 700; cursor: pointer; transition: transform 0.1s; }\n        .lr-btn-prompt-yes:active { transform: scale(0.97); }\n        .lr-btn-prompt-no { flex: 1; background: transparent; padding: 8px; border-radius: 8px; font-size: 13px; font-weight: 600; cursor: pointer; transition: background 0.2s; }\n\n        .lr-error-text { font-size: 12px; font-weight: 600; margin-bottom: 8px; display: none; animation: lr-fadeIn 0.2s ease-out; }\n        .lr-error-text.lr-show { display: block; }\n\n        .lr-review-row { display: flex; justify-content: space-between; align-items: flex-start; padding: 8px 0; font-size: 13px; }\n        .lr-review-row:last-child { border-bottom: none; }\n        .lr-review-label { font-weight: 500; opacity: 0.7; white-space: nowrap; }\n        .lr-review-value { font-weight: 600; flex: 1; padding-left: 10px; word-break: break-word; max-height: 80px; overflow-y: auto; }\n        .lr-review-edit { font-weight: 700; cursor: pointer; text-decoration: underline; font-size: 12px; background: none; border: none; flex-shrink: 0; margin-left: 8px; }\n        #lr-speech-bubble { position: fixed; bottom: 27px; right: 154px; z-index: 999997; display: none; align-items: center; cursor: pointer; user-select: none; -webkit-user-select: none; animation: lr-bubble-popin 0.45s cubic-bezier(0.16, 1, 0.3, 1) forwards; transition: transform 0.2s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.4s ease; }\n        #lr-speech-bubble:hover { transform: translateY(-2px); }\n        #lr-speech-bubble:active { transform: translateY(0) scale(0.98); }\n        #lr-speech-bubble.lr-bubble-fadeout { opacity: 0 !important; transform: translateX(8px) scale(0.95) !important; pointer-events: none !important; transition: opacity 0.5s cubic-bezier(0.4, 0, 0.2, 1), transform 0.5s cubic-bezier(0.4, 0, 0.2, 1) !important; }\n        .lr-bubble-card { display: inline-flex; align-items: center; gap: 8px; padding: 8px 10px 8px 14px; border-radius: 20px; font-size: 13px; font-weight: 600; line-height: 1.3; letter-spacing: -0.1px; position: relative; white-space: nowrap; border: 1.5px solid ${d}; background: #1a1917; color: #f3f4f6; box-shadow: 0 10px 28px rgba(0,0,0,0.45), 0 0 12px rgba(184,134,11,0.25); transition: background-color 0.4s ease, border-color 0.4s ease, color 0.4s ease, box-shadow 0.4s ease; }\n        .lr-bubble-card::after { content: ""; position: absolute; right: -6px; top: 50%; margin-top: -5px; width: 10px; height: 10px; background: inherit; border-top: 1.5px solid ${d}; border-right: 1.5px solid ${d}; transform: rotate(45deg); border-top-right-radius: 2px; pointer-events: none; }\n        .lr-bubble-text { max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; display: inline-block; }\n        .lr-bubble-close { background: none; border: none; cursor: pointer; padding: 0; display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 50%; opacity: 0.6; color: #94a3b8; transition: opacity 0.2s, background-color 0.2s, transform 0.2s, color 0.2s; flex-shrink: 0; }\n        .lr-bubble-close svg { width: 10px; height: 10px; stroke: currentColor; display: block; }\n        .lr-bubble-close:hover { opacity: 1; color: #ffffff; background: rgba(255,255,255,0.12); transform: scale(1.15); }\n        .lr-theme-light .lr-bubble-card { background: #ffffff; color: #1a1a1a; border-color: ${d}; box-shadow: 0 8px 24px rgba(0,0,0,0.08), 0 2px 8px rgba(184,134,11,0.2); }\n        .lr-theme-light .lr-bubble-close { color: #64748b; }\n        .lr-theme-light .lr-bubble-close:hover { color: #1a1a1a; background: rgba(0,0,0,0.06); }\n        .lr-theme-dark .lr-bubble-card { background: #1a1917; color: #f3f4f6; border-color: ${d}; box-shadow: 0 10px 28px rgba(0,0,0,0.45), 0 0 12px rgba(184,134,11,0.25); }\n        .lr-theme-dark .lr-bubble-close { color: #94a3b8; }\n        .lr-theme-dark .lr-bubble-close:hover { color: #ffffff; background: rgba(255,255,255,0.12); }\n        @keyframes lr-bubble-popin { 0% { opacity: 0; transform: translateX(10px) scale(0.92); } 100% { opacity: 1; transform: translateX(0) scale(1); } }\n\n        @media (max-width: 480px) {\n            #lr-chat-window { left: 0; right: 0; width: 100%; height: 100dvh; max-height: none; bottom: 0; border-radius: 24px 24px 0 0; transform: translateY(100%); }\n            #lr-header { padding: 12px 14px; gap: 8px; }\n            .lr-header-left { gap: 10px; }\n            .lr-logo { width: 34px; height: 34px; font-size: 16px; }\n            .lr-header-title { font-size: 15px; }\n            .lr-header-status { font-size: clamp(9.5px, 2.7vw, 11px); gap: 5px; }\n            .lr-status-dot { width: 7px; height: 7px; }\n            .lr-header-actions { gap: 8px; }\n            #lr-reset svg, #lr-close svg, #lr-theme-toggle svg { width: 18px; height: 18px; }\n            #lr-chat-window.lr-open { transform: translateY(0); }\n            #lr-chat-btn { height: 44px; width: 98px; padding: 0 15px 0 12px; bottom: 16px; right: 16px; gap: 8px; }\n            #lr-chat-btn:hover { width: 98px !important; padding: 0 15px 0 12px !important; gap: 8px !important; }\n            #lr-chat-btn:hover .lr-btn-label { max-width: 58px !important; }\n            .lr-btn-icon-wrap { width: 20px; height: 20px; }\n            .lr-btn-icon-wrap svg { width: 18px !important; height: 18px !important; }\n            .lr-btn-label { font-size: 13.5px; max-width: 58px; }\n            .lr-btn-status-dot { width: 7px; height: 7px; top: -2px; right: -2px; border-width: 1.5px; }\n            @keyframes lr-btn-morph-cycle {\n                0% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0); box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 10px rgba(184,134,11,0.18); border-color: ${d}; width: 98px; padding: 0 15px 0 12px; gap: 8px; }\n                8% { transform: perspective(600px) rotateY(-16deg) rotateX(5deg) translateY(-2px) scale(1.02); box-shadow: 0 16px 36px rgba(0,0,0,0.45), 0 0 20px rgba(184,134,11,0.35); border-color: rgba(184,134,11, 0.95); width: 98px; padding: 0 15px 0 12px; gap: 8px; }\n                14% { transform: perspective(600px) rotateY(3deg) rotateX(-1deg) translateY(-1px); width: 98px; padding: 0 15px 0 12px; gap: 8px; }\n                20% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0); border-color: ${d}; width: 98px; padding: 0 15px 0 12px; gap: 8px; }\n                42%, 66% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0); box-shadow: 0 8px 24px rgba(0,0,0,0.32), 0 0 14px rgba(184,134,11,0.22); width: 44px; padding: 0 10.5px; gap: 0px; }\n                90%, 100% { transform: perspective(600px) rotateY(0deg) rotateX(0deg) translateY(0); box-shadow: 0 8px 24px rgba(0,0,0,0.3), 0 0 10px rgba(184,134,11,0.18); border-color: ${d}; width: 98px; padding: 0 15px 0 12px; gap: 8px; }\n            }\n            @keyframes lr-label-morph-cycle {\n                0%, 20% { opacity: 1; max-width: 58px; transform: translateX(0); }\n                26% { opacity: 0.6; }\n                38%, 68% { opacity: 0; max-width: 0px; transform: translateX(-3px); }\n                75% { opacity: 0; max-width: 32px; transform: translateX(-2px); }\n                88%, 100% { opacity: 1; max-width: 58px; transform: translateX(0); }\n            }\n            .lr-msg { max-width: 85%; }\n            .lr-quick-tool-btn { height: 31px; padding: 0 10px; font-size: 12px; gap: 5px; }\n            .lr-quick-tool-btn svg { width: 13px !important; height: 13px !important; }\n            #lr-send { width: 36px; height: 36px; }\n            #lr-input { min-height: 36px; font-size: 16px; }\n            .lr-step-input { font-size: 16px; }\n            .lr-quick-actions { padding-left: 0; }\n            .lr-action-chip { width: 100%; min-width: 0; justify-content: center; }\n            .lr-treatment-backdrop { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.65); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px); z-index: 1000000; display: none; opacity: 0; transition: opacity 0.3s ease; }
            .lr-treatment-backdrop.is-open { display: block; opacity: 1; }
            .lr-treatment-picker-menu { position: fixed !important; left: 0 !important; right: 0 !important; bottom: 0 !important; top: auto !important; width: 100% !important; max-height: 80vh !important; border-radius: 24px 24px 0 0 !important; padding: 10px 18px max(24px, env(safe-area-inset-bottom)) 18px !important; box-sizing: border-box !important; border-bottom: none !important; border-left: none !important; border-right: none !important; border-top: 1.5px solid rgba(184,134,11, 0.45) !important; box-shadow: 0 -12px 48px rgba(0, 0, 0, 0.7) !important; z-index: 1000001 !important; display: flex !important; transform: translateY(100%) !important; transition: transform 0.32s cubic-bezier(0.2, 0.8, 0.2, 1), visibility 0.32s ease !important; visibility: hidden !important; pointer-events: none !important; }
            .lr-treatment-picker-menu.is-open { transform: translateY(0) !important; visibility: visible !important; pointer-events: auto !important; }
            .lr-picker-handle { display: block; width: 38px; height: 4.5px; border-radius: 3px; margin: 4px auto 14px auto; opacity: 0.35; }
            .lr-theme-dark .lr-picker-handle { background: #ffffff; }
            .lr-theme-light .lr-picker-handle { background: #000000; }
            .lr-picker-header { display: flex; align-items: center; justify-content: space-between; padding-bottom: 12px; margin-bottom: 6px; border-bottom: 1px solid rgba(184,134,11, 0.2); width: 100%; }
            .lr-picker-title { font-size: 15px; font-weight: 700; letter-spacing: -0.2px; }
            .lr-theme-dark .lr-picker-title { color: #ffffff; }
            .lr-theme-light .lr-picker-title { color: #1a1a1a; }
            .lr-picker-close-btn { background: none; border: none; cursor: pointer; padding: 4px; display: flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 50%; opacity: 0.65; transition: all 0.2s; }
            .lr-picker-close-btn svg { width: 18px; height: 18px; stroke: currentColor; }
            .lr-theme-dark .lr-picker-close-btn { color: #ffffff; }
            .lr-theme-light .lr-picker-close-btn { color: #1a1a1a; }
            .lr-picker-close-btn:hover { opacity: 1; background: rgba(184,134,11, 0.15); }
            .lr-treatment-option { padding: 13px 16px !important; font-size: 14.5px !important; border-radius: 12px !important; }\n            .lr-branding { font-size: 9.5px; padding: 8px 12px max(26px, calc(env(safe-area-inset-bottom, 0px) + 14px)) 12px; white-space: nowrap; }\n            .lr-consent-screen { top: 64px; bottom: max(50px, calc(env(safe-area-inset-bottom, 0px) + 34px)); padding: 12px; }\n            .lr-consent-box { padding: 16px; border-radius: 16px; max-width: 100%; }\n            .lr-consent-title { font-size: 16px; margin-bottom: 8px; }\n            .lr-consent-badge { padding: 6px 10px; font-size: 12px; margin-bottom: 10px; }\n            .lr-consent-text { font-size: 13px; line-height: 1.45; margin-bottom: 12px; }\n            .lr-consent-btn { padding: 12px; font-size: 14.5px; margin-bottom: 6px; }\n            .lr-emergency-actions { gap: 6px; }\n            .lr-emergency-btn { padding: 8px 6px; }\n            .lr-em-btn-top { font-size: 11.5px; gap: 4px; }\n            .lr-em-btn-top svg { width: 13px; height: 13px; }\n            .lr-em-btn-sub { font-size: 10.5px; }\n            .lr-emergency-999-text { font-size: 10.5px; line-height: 1.4; }\n            .lr-msg.bot.lr-msg-emergency { max-width: 90%; padding: 11px 12px 9px 12px; }\n            .lr-emergency-text { font-size: 12.5px; margin-bottom: 10px; }\n            .lr-emergency-buttons { gap: 7px; }\n            .lr-emergency-sub-row { gap: 7px; }\n            .lr-em-card-btn-main { padding: 10px 12px; font-size: 13px; }\n            .lr-em-card-btn-sub, .lr-em-card-btn-999 { padding: 8px 8px; font-size: 12px; }\n            #lr-speech-bubble { bottom: 21px; right: 136px; }\n            .lr-bubble-card { padding: 6px 8px 6px 12px; font-size: 12px; }\n            .lr-bubble-text { max-width: calc(100vw - 120px); }\n            .lr-bubble-close { width: 16px; height: 16px; margin-left: 2px; }\n            #lr-messages { -webkit-overflow-scrolling: touch; scroll-behavior: smooth; }\n            #lr-chat-window button, #lr-chat-window a, #lr-input, .lr-step-input { touch-action: manipulation; }\n            #lr-chat-window.lr-kb-open { border-radius: 0 !important; }\n            #lr-chat-window.lr-kb-open #lr-quick-tools { display: none !important; }\n            #lr-chat-window.lr-kb-open .lr-branding { display: none !important; }\n            #lr-chat-window.lr-kb-open #lr-input-area { padding: 8px 12px 8px 12px !important; }\n            #lr-chat-window.lr-kb-open #lr-messages { padding-bottom: 16px !important; }\n        }\n\n        @media (prefers-reduced-motion: reduce) {\n            #lr-chat-window {\n                transition: opacity 0.3s ease, visibility 0.3s ease !important;\n                transform: none !important;\n            }\n            #lr-chat-window:not(.lr-open) {\n                opacity: 0;\n                visibility: hidden;\n            }\n            #lr-chat-window.lr-open {\n                opacity: 1;\n                visibility: visible;\n            }\n            #lr-backdrop {\n                transition: opacity 0.3s ease, visibility 0.3s ease !important;\n            }\n            #lr-input.lr-input-glow {\n                animation: none !important;\n                box-shadow: 0 0 0 2px rgba(184,134,11, 0.45), 0 0 10px rgba(184,134,11, 0.25) !important;\n            }\n            #lr-input::placeholder {\n                transition: none !important;\n            }\n            #lr-chat-btn { animation: none !important; box-shadow: 0 8px 32px rgba(0,0,0,0.35), 0 0 14px rgba(184,134,11,0.25) !important; transform: none !important; transition: none !important; }\n            #lr-chat-btn.lr-anim-flip-morph, #lr-chat-btn.lr-anim-flip-morph .lr-btn-label { animation: none !important; }
            .lr-btn-shine { animation: none !important; opacity: 0 !important; display: none !important; }\n            .lr-btn-label { opacity: 1 !important; max-width: none !important; transform: none !important; }\n            #lr-speech-bubble { animation: none !important; transition: opacity 0.3s ease !important; }\n            #lr-speech-bubble.lr-bubble-fadeout { transition: opacity 0.3s ease !important; transform: none !important; }\n            #btn-book-visit.lr-details-prompt { animation: none !important; box-shadow: 0 0 0 2px rgba(184,134,11, 0.45) !important; border-color: rgba(184,134,11, 0.75) !important; }\n            .lr-quick-tool-btn { transition: none !important; }\n        }\n    `;
    }
    P.innerHTML = buildWidgetCss();
    document.head.appendChild(P);

    function D() {
        const e = new Date;
        const t = e.getDay();
        const n = e.getHours();
        if (!openDays.includes(t)) return false;
        if (n < openHour || n >= closeHour) return false;
        return true
    }
    const q = document.createElement("div");
    q.id = "lr-widget-container";
    q.innerHTML = `\n        <div id="lr-backdrop"></div>\n        <button id="lr-chat-btn" aria-label="Open Chat"><span class="lr-btn-shine" aria-hidden="true"></span><div class="lr-btn-icon-wrap">${T}<div class="lr-btn-status-dot ${D()?'lr-online':'lr-offline'}" id="lr-btn-dot"></div></div><span class="lr-btn-label">Ask us</span></button>\n        <div id="lr-speech-bubble" class="lr-speech-bubble" style="display:none;" role="status">\n            <div class="lr-bubble-card">\n                <span class="lr-bubble-text" id="lr-bubble-text"></span>\n                <button type="button" id="lr-bubble-close" class="lr-bubble-close" aria-label="Close" title="Close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>\n            </div>\n        </div>\n        <div id="lr-chat-window">\n            <div id="lr-header">\n                <div class="lr-header-left">\n                    <div class="lr-logo">${renderHeaderLogo()}</div>\n                    <div class="lr-header-text">\n                        <span class="lr-header-title">${i}</span>\n                        <div class="lr-header-status">\n                            <div class="lr-status-dot"></div>\n                            <span class="lr-status-text">${D()?"Open now · Replies instantly":"Clinic closed · Assistant replies instantly"}</span>\n                        </div>\n                    </div>\n                </div>\n                <div class="lr-header-actions">\n                    <button id="lr-theme-toggle" title="Toggle Theme"></button>\n                    <button id="lr-reset" title="Start again">${I}</button>\n                    <button id="lr-close">${B}</button>\n                </div>\n            </div>\n            \n            \x3c!-- CONSENT SCREEN --\x3e\n            <div id="lr-consent-screen" class="lr-consent-screen">\n                <div class="lr-consent-box">\n                    <div class="lr-consent-title">Before we start</div>\n                    <div class="lr-consent-badge" id="lr-consent-badge">${H(preparedByLabel)}</div>\n                    <p class="lr-consent-text" id="lr-consent-text">AI assistant, not medical advice. Please don't share personal or health details. ${H(emergencyCfg.consent_text)} Chats are saved for up to 90 days and can be seen by practice staff.</p>\n                    <button id="lr-consent-btn" class="lr-consent-btn">Start chat</button>\n                    <div class="lr-consent-terms-wrap">\n                        <a href="${j(h)}" target="_blank" rel="noopener noreferrer" class="lr-consent-link" id="lr-consent-privacy-link">Privacy Policy</a>\n                    </div>\n                </div>\n            </div>\n\n            <div id="lr-messages"></div>\n            <div class="lr-fade-bottom"></div>\n            <div id="lr-input-area">\n                <div id="lr-quick-tools">\n                    <button type="button" id="btn-book-visit" class="lr-quick-tool-btn" title="Book Visit" aria-label="Book Visit">${_}<span>Book Visit</span></button>\n                </div>\n                <div class="lr-input-row">\n                    <textarea id="lr-input" placeholder="Ask a question..." rows="1"></textarea>\n                    <button id="lr-send" aria-label="Send">${C}</button>\n                </div>\n            </div>\n            <div class="lr-branding"><span class="lr-warning-text" id="lr-footer-warning">AI assistant · Confirm prices with clinic · ${H(emergencyCfg.footer_text)}</span></div>\n            <div id="lr-confirm-modal" class="lr-modal-overlay">\n                <div class="lr-modal-card">\n                    <div class="lr-modal-title">Start over?</div>\n                    <div class="lr-modal-text">This clears the chat from this browser tab only.</div>\n                    <div class="lr-modal-actions">\n                        <button id="lr-confirm-cancel" class="lr-modal-btn lr-modal-btn-cancel">Cancel</button>\n                        <button id="lr-confirm-yes" class="lr-modal-btn lr-modal-btn-confirm">Yes, start over</button>\n                    </div>\n                </div>\n            </div>\n        </div>\n    `;
    document.body.appendChild(q);
    const O = document.getElementById("lr-chat-btn");
    const W = document.getElementById("lr-chat-window");
    const Y = document.getElementById("lr-backdrop");
    const R = document.getElementById("lr-close");
    const V = document.getElementById("lr-reset");
    const J = document.getElementById("lr-input");
    const U = document.getElementById("lr-send");
    const G = document.getElementById("lr-messages");
    const X = document.getElementById("btn-book-visit");
    const Z = document.getElementById("lr-theme-toggle");
    const K = document.getElementById("lr-confirm-modal");
    const Q = document.getElementById("lr-confirm-cancel");
    const ee = document.getElementById("lr-confirm-yes");
    const te = document.getElementById("lr-consent-screen");
    const ne = document.getElementById("lr-consent-chk");
    const re = document.getElementById("lr-consent-btn");
    const _bbl = document.getElementById("lr-speech-bubble");
    const _bblTxt = document.getElementById("lr-bubble-text");
    const _bblCls = document.getElementById("lr-bubble-close");
    let _bblShowT = null;
    let _bblFadeT = null;

    function _dismissBbl(inst) {
        if (_bblShowT) {
            clearTimeout(_bblShowT);
            _bblShowT = null
        }
        if (_bblFadeT) {
            clearTimeout(_bblFadeT);
            _bblFadeT = null
        }
        try {
            sessionStorage.setItem("ranfie_bubble_shown", "1")
        } catch (e) {}
        if (!_bbl) return;
        if (inst) {
            _bbl.style.display = "none";
            _bbl.classList.remove("lr-bubble-fadeout");
        } else {
            _bbl.classList.add("lr-bubble-fadeout");
            setTimeout(() => {
                _bbl.style.display = "none";
                _bbl.classList.remove("lr-bubble-fadeout");
            }, 500);
        }
    }
    if (_bbl) {
        _bbl.onclick = e => {
            e.stopPropagation();
            _dismissBbl(true);
            se();
        };
    }
    if (_bblCls) {
        _bblCls.onclick = e => {
            e.stopPropagation();
            _dismissBbl(false);
        };
    }
    let _bblShown = false;
    try {
        _bblShown = !!sessionStorage.getItem("ranfie_bubble_shown")
    } catch (e) {}
    if (!_bblShown) {
        _bblShowT = setTimeout(() => {
            let alreadyShown = false;
            try {
                alreadyShown = !!sessionStorage.getItem("ranfie_bubble_shown")
            } catch (e) {}
            if (oe || alreadyShown || !_bbl || !_bblTxt) return;
            try {
                sessionStorage.setItem("ranfie_bubble_shown", "1")
            } catch (e) {}
            const isClosed = !D();
            _bblTxt.textContent = isClosed ? bubbleClosedText : bubbleOpenText;
            _bbl.style.display = "flex";
            _bblFadeT = setTimeout(() => {
                _dismissBbl(false)
            }, 8000);
        }, 4000);
    }
    let oe = false;
    Y.onclick = () => {
        ce()
    };
    fetch(r).then(e => e.ok ? e.json() : Promise.reject(e.status)).then(e => {
        if (e.widget_token && !l) l = e.widget_token;
        if (e.client_name) {
            i = e.client_name;
            document.querySelector(".lr-header-title").innerText = i
        }
        e.quick_actions && (a = e.quick_actions.filter(x => String(x).toLowerCase() !== "book appointment"));
        e.welcome_message && (s = e.welcome_message);
        if (e.bubble_open_text) bubbleOpenText = e.bubble_open_text;
        if (e.bubble_closed_text) bubbleClosedText = e.bubble_closed_text;
        if (e.clinic_phone) clinicPhone = e.clinic_phone;
        else if (e.locations && e.locations[0] && e.locations[0].phone) clinicPhone = e.locations[0].phone;
        if (e.clinic_email) clinicEmail = e.clinic_email;
        else if (e.locations && e.locations[0] && e.locations[0].email) clinicEmail = e.locations[0].email;
        if (Array.isArray(e.lead_form_treatments) && e.lead_form_treatments.length > 0) {
            ke_treatments = e.lead_form_treatments.map(t => ({ val: String(t), label: String(t) }));
        }
        if (e.hours) {
            if (Array.isArray(e.hours.open_days)) openDays = e.hours.open_days;
            if (typeof e.hours.open_hour === "number") openHour = e.hours.open_hour;
            if (typeof e.hours.close_hour === "number") closeHour = e.hours.close_hour;
            const isOpenNow = D();
            const btnDot = document.getElementById("lr-btn-dot");
            if (btnDot) {
                btnDot.classList.toggle("lr-online", isOpenNow);
                btnDot.classList.toggle("lr-offline", !isOpenNow);
            }
            const statusTextEl = document.querySelector(".lr-status-text");
            if (statusTextEl) {
                statusTextEl.textContent = isOpenNow ? "Open now · Replies instantly" : "Clinic closed · Assistant replies instantly";
            }
            const statusDot = document.querySelector(".lr-status-dot");
            if (statusDot) {
                statusDot.style.background = isOpenNow ? "#22c55e" : "#ef4444";
                statusDot.style.boxShadow = isOpenNow ? "0 0 8px #22c55e" : "0 0 8px #ef4444";
            }
        }
        if (e.limits) {
            if (!k_cfg.sessionLimit && typeof e.limits.session_limit === "number") f = e.limits.session_limit;
            if (!k_cfg.dailyLimit && typeof e.limits.daily_limit === "number") x = e.limits.daily_limit;
            if (e.limits.limit_reached_title) limitTitle = e.limits.limit_reached_title;
            if (e.limits.limit_reached_subtext) limitSubtext = e.limits.limit_reached_subtext;
        }
        if (e.emergency) {
            emergencyCfg = Object.assign({}, emergencyCfg, e.emergency);
            const cText = document.getElementById("lr-consent-text");
            if (cText) cText.textContent = `AI assistant, not medical advice. Please don't share personal or health details. ${emergencyCfg.consent_text} Chats are saved for up to 90 days and can be seen by practice staff.`;
            const fWarn = document.getElementById("lr-footer-warning");
            if (fWarn) fWarn.textContent = `AI assistant · Confirm prices with clinic · ${emergencyCfg.footer_text}`;
        }
        if (e.portal && e.portal.prepared_by_label) {
            preparedByLabel = e.portal.prepared_by_label;
            const badgeEl = document.getElementById("lr-consent-badge");
            if (badgeEl) badgeEl.textContent = preparedByLabel;
        }
        if (e.privacy_policy_url && !k_cfg.privacyUrl) {
            h = e.privacy_policy_url;
            document.querySelectorAll("#lr-consent-privacy-link, .lr-privacy-link").forEach(el => {
                el.href = j(h);
            });
        }
        if (e.branding) {
            const prevC = c, prevD = d;
            e.branding.primary_color && (c = e.branding.primary_color);
            e.branding.accent_color && (d = e.branding.accent_color);
            e.branding.background_color && (p = e.branding.background_color);
            e.branding.text_color && (m = e.branding.text_color);
            if ("logo_url" in e.branding) logoUrl = e.branding.logo_url || null;
            if (c !== prevC || d !== prevD) {
                P.innerHTML = buildWidgetCss();
            }
            const hdrLogo = document.querySelector(".lr-logo");
            if (hdrLogo) hdrLogo.innerHTML = renderHeaderLogo();
            if ("booking_url" in e.branding) { g = (e.branding.booking_url || "").trim(); }
            F = A()
        }
    }).catch(e => console.log("Using default config", e));
    const le = localStorage.getItem("ranfie_theme") || "dark";
    W.classList.add(`lr-theme-${le}`);
    q.classList.add(`lr-theme-${le}`);
    Z.innerHTML = le === "dark" ? z : M;
    Z.onclick = () => {
        if (W.classList.contains("lr-theme-dark")) {
            W.classList.remove("lr-theme-dark");
            W.classList.add("lr-theme-light");
            q.classList.remove("lr-theme-dark");
            q.classList.add("lr-theme-light");
            localStorage.setItem("ranfie_theme", "light");
            Z.innerHTML = M
        } else {
            W.classList.remove("lr-theme-light");
            W.classList.add("lr-theme-dark");
            q.classList.remove("lr-theme-light");
            q.classList.add("lr-theme-dark");
            localStorage.setItem("ranfie_theme", "dark");
            Z.innerHTML = z
        }
    };

    function getLocalDateStr() {
        const d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    function getNextResetTime() {
        const now = new Date();
        const nextMidnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 0, 0, 0, 0);
        return nextMidnight.getTime();
    }

    function formatResetTime(resetAt) {
        const now = new Date();
        const resetDate = new Date(resetAt);
        const diffMs = Math.max(0, resetAt - now.getTime());
        const totalMinutes = Math.max(1, Math.round(diffMs / (1000 * 60)));
        const hours = Math.floor(totalMinutes / 60);
        const mins = totalMinutes % 60;
        let timeLeft = "";
        if (hours > 0 && mins > 0) {
            timeLeft = `${hours} hour${hours > 1 ? "s" : ""} ${mins} min${mins > 1 ? "s" : ""}`;
        } else if (hours > 0) {
            timeLeft = `${hours} hour${hours > 1 ? "s" : ""}`;
        } else if (mins > 0) {
            timeLeft = `${mins} minute${mins > 1 ? "s" : ""}`;
        } else {
            timeLeft = "less than a minute";
        }

        const timeStr = resetDate.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
        const isTomorrow = resetDate.getDate() !== now.getDate();
        const resetWhen = isTomorrow ? `${timeStr} tomorrow` : timeStr;

        return {
            timeStr: resetWhen,
            timeLeft: timeLeft
        };
    }

    function getLimitData() {
        const localDate = getLocalDateStr();
        let data = null;
        try {
            data = JSON.parse(localStorage.getItem("ranfie_limit_data") || "null");
        } catch (e) {}

        const now = Date.now();
        if (!data || data.date !== localDate || (data.resetAt && now >= data.resetAt)) {
            data = {
                date: localDate,
                count: 0,
                resetAt: getNextResetTime()
            };
            try {
                localStorage.setItem("ranfie_limit_data", JSON.stringify(data));
            } catch (e) {}
            v = 0;
        } else if (!data.resetAt) {
            data.resetAt = getNextResetTime();
            try {
                localStorage.setItem("ranfie_limit_data", JSON.stringify(data));
            } catch (e) {}
        }
        return data;
    }

    function isLimitReached() {
        const data = getLimitData();
        return (data.count >= x || v >= f);
    }

    function applyLimitDisabledState() {
        J.disabled = true;
        U.disabled = true;
        J.value = "";
        J.placeholder = "Chat limit reached";
        J.classList.add("lr-disabled-state");
        J.classList.remove("lr-input-glow");
    }

    function unlockChat(showNotice = false) {
        if (_limitUnlockTimer) {
            clearTimeout(_limitUnlockTimer);
            _limitUnlockTimer = null;
        }
        J.disabled = false;
        U.disabled = false;
        J.classList.remove("lr-disabled-state");
        J.placeholder = "Ask a question...";
        if (showNotice) {
            const lastMsg = w.length > 0 ? w[w.length - 1] : null;
            if (lastMsg && (lastMsg.isLimitNotice || (lastMsg.content && lastMsg.content.includes("reached today's chat limit")))) {
                ue("system", "Chat unlocked. You may now send a message.", pe());
            }
        }
    }

    function checkAndUnlockChat() {
        const data = getLimitData();
        const now = Date.now();
        if (data.resetAt && now >= data.resetAt) {
            const newData = {
                date: getLocalDateStr(),
                count: 0,
                resetAt: getNextResetTime()
            };
            try {
                localStorage.setItem("ranfie_limit_data", JSON.stringify(newData));
            } catch (e) {}
            v = 0;
            unlockChat(true);
            return true;
        } else if (!isLimitReached()) {
            if (J.disabled && J.placeholder === "Chat limit reached") {
                unlockChat(true);
            }
            return true;
        }
        return false;
    }

    function scheduleAutoUnlock(resetAt) {
        if (_limitUnlockTimer) clearTimeout(_limitUnlockTimer);
        const msUntilReset = Math.max(0, resetAt - Date.now()) + 500;
        if (msUntilReset < 2147483647) {
            _limitUnlockTimer = setTimeout(() => {
                checkAndUnlockChat();
            }, msUntilReset);
        }
    }

    function renderLimitNoticeDOM(resetInfo, timeStr) {
        const row = document.createElement("div");
        row.className = "lr-msg-row bot";
        const msgDiv = document.createElement("div");
        msgDiv.className = "lr-msg bot lr-limit-msg";
        const cleanPhone = clinicPhone.replace(/\s+/g, "");

        let html = `<div class="lr-msg-text">`;
        html += `<p style="margin: 0 0 8px 0; font-weight: 500; line-height: 1.5;">${H(limitTitle)} Please try again after <strong>${H(resetInfo.timeStr)}</strong> (in ${H(resetInfo.timeLeft)}).</p>`;
        html += `<p style="margin: 0 0 10px 0; font-size: 13px; opacity: 0.9; line-height: 1.4;">${H(limitSubtext)}</p>`;
        html += `<div class="lr-contact-actions" style="margin-top: 8px;">`;
        html += `<a href="${j("tel:" + cleanPhone)}" class="lr-contact-btn">📞 Call Clinic</a>`;
        html += `<a href="${j("mailto:" + clinicEmail)}" class="lr-contact-btn">✉️ Email Clinic</a>`;
        html += `</div>`;
        html += `</div>`;
        html += `<div class="lr-msg-footer">${renderTimestampHtml(timeStr || pe())}</div>`;

        msgDiv.innerHTML = html;
        row.innerHTML = F;
        row.appendChild(msgDiv);

        const spacer = document.querySelector(".lr-spacer");
        spacer ? G.insertBefore(row, spacer) : G.appendChild(row);
        setTimeout(() => {
            G.scrollTop = G.scrollHeight;
        }, 50);
    }

    function showLimitReached(explicitResetAt = null) {
        const data = getLimitData();
        const resetAt = explicitResetAt || data.resetAt || getNextResetTime();

        applyLimitDisabledState();
        scheduleAutoUnlock(resetAt);

        const lastMsg = w.length > 0 ? w[w.length - 1] : null;
        if (lastMsg && (lastMsg.isLimitNotice || (lastMsg.role === "assistant" && lastMsg.content && lastMsg.content.includes("reached today's chat limit")))) {
            return;
        }

        const resetInfo = formatResetTime(resetAt);
        const timeNow = pe();
        const limitNoticeText = `${limitTitle} Please try again after ${resetInfo.timeStr} (in ${resetInfo.timeLeft}). ${limitSubtext}`;

        w.push({
            role: "assistant",
            content: limitNoticeText,
            time: timeNow,
            isLimitNotice: true,
            sources: []
        });
        be();

        renderLimitNoticeDOM(resetInfo, timeNow);
    }

    function ie() {
        if (checkAndUnlockChat()) {
            return true;
        }
        if (isLimitReached()) {
            applyLimitDisabledState();
            return false;
        }
        if (J.disabled && J.placeholder === "Chat limit reached") {
            unlockChat();
        }
        return true;
    }

    function ae() {
        v++;
        const data = getLimitData();
        data.count = (data.count || 0) + 1;
        try {
            localStorage.setItem("ranfie_limit_data", JSON.stringify(data));
        } catch (e) {}
    }

    let _widgetHistoryDepth = 0;
    let _suppressPopstate = 0;

    try {
        if (window.history && window.history.state && window.history.state.__lrWidget) {
            window.history.replaceState(null, "", window.location.href);
        }
    } catch (err) {}

    function _pushWidgetHistory(layer) {
        try {
            if (!window.history || !window.history.pushState) return;
            _widgetHistoryDepth++;
            window.history.pushState({
                __lrWidget: true,
                layer: layer,
                depth: _widgetHistoryDepth
            }, "", window.location.href);
        } catch (err) {}
    }

    function _popWidgetHistory(steps) {
        const count = Math.min(steps || 1, _widgetHistoryDepth);
        if (count <= 0) return;
        _widgetHistoryDepth -= count;
        try {
            if (window.history && window.history.go) {
                _suppressPopstate++;
                window.history.go(-count);
            }
        } catch (err) {}
    }

    window.addEventListener("popstate", () => {
        if (_suppressPopstate > 0) {
            _suppressPopstate--;
            return;
        }
        if (!oe) {
            _widgetHistoryDepth = 0;
            return;
        }
        if (_widgetHistoryDepth > 0) {
            _widgetHistoryDepth--;
        }
        const pickerMenu = document.getElementById("lr-treatment-menu");
        if (pickerMenu && pickerMenu.classList.contains("is-open")) {
            window.closeTreatmentPicker(true);
            return;
        }
        if (K.classList.contains("lr-show")) {
            K.classList.remove("lr-show");
            return;
        }
        if (Ee > 0 || document.getElementById("lr-lead-step-card")) {
            window.cancelLeadFlow(true);
            return;
        }
        ce(true);
    });

    function se() {
        if (oe) return;
        _dismissBbl(true);
        _stopBtnAnimation();
        oe = true;
        _pushWidgetHistory("chat");
        W.classList.add("lr-open");
        O.classList.add("lr-hidden");
        if (window.innerWidth <= 480) {
            Y.classList.add("lr-show");
            document.body.style.overflow = "hidden";
            _baseViewportH = (window.visualViewport ? window.visualViewport.height : window.innerHeight) || window.innerHeight;
            _syncMobileViewport();
        }
        refreshTimestamps();
        setTimeout(() => {
            G.scrollTop = G.scrollHeight
        }, 100);
        const e = localStorage.getItem(NOTICE_STORAGE_KEY) === "true";
        if (e) {
            const e = sessionStorage.getItem("ranfie_chat_log");
            if (!e && !y) {
                y = true;
                xe(s, true)
            }
        }
    }

    function ce(fromPopstate) {
        if (!oe) return;
        oe = false;
        W.classList.remove("lr-open");
        O.classList.remove("lr-hidden");
        Y.classList.remove("lr-show");
        document.body.style.overflow = "";
        document.activeElement === J && J.blur();
        W.classList.remove("lr-kb-open");
        W.style.top = "";
        W.style.height = "";
        W.style.bottom = "";
        _wasKbOpen = false;
        _scrollReplyToStartEl = null;
        _clearDetailsPrompt();
        _scheduleNextAnimation();
        if (fromPopstate !== true && _widgetHistoryDepth > 0) {
            _popWidgetHistory(_widgetHistoryDepth);
        }
        try {
            window.parent.postMessage({ action: 'closePlanChat' }, '*');
        } catch(err) {}
    }
    O.onclick = e => {
        e.stopPropagation();
        oe ? ce(false) : se()
    };
    R.onclick = () => ce(false);
    document.addEventListener("click", e => {
        !oe || W.contains(e.target) || O.contains(e.target) || Y.contains(e.target) || ce(false)
    });
    W.addEventListener("click", e => e.stopPropagation());
    let _baseViewportH = (window.visualViewport ? window.visualViewport.height : window.innerHeight) || window.innerHeight;
    let _wasKbOpen = false;
    let _scrollReplyToStartEl = null;

    function _isMobileView() {
        return window.innerWidth <= 480;
    }

    function _isTypingElement(el) {
        if (!el || !W.contains(el)) return false;
        const tag = el.tagName;
        return tag === "TEXTAREA" || (tag === "INPUT" && !["hidden", "checkbox", "radio", "button", "submit"].includes((el.type || "").toLowerCase()));
    }

    function _syncMobileViewport() {
        if (!oe || !_isMobileView()) {
            W.classList.remove("lr-kb-open");
            W.style.top = "";
            W.style.height = "";
            W.style.bottom = "";
            _wasKbOpen = false;
            return;
        }
        const vv = window.visualViewport;
        const vvH = vv ? vv.height : window.innerHeight;
        const vvTop = vv ? vv.offsetTop : 0;

        if (!_isTypingElement(document.activeElement) && vvH > _baseViewportH) {
            _baseViewportH = vvH;
        }
        if (vvH > _baseViewportH) {
            _baseViewportH = vvH;
        }

        const heightDiff = _baseViewportH - vvH;
        const isKbOpen = heightDiff > 110 || (_isTypingElement(document.activeElement) && heightDiff > 50);

        W.style.top = vvTop + "px";
        W.style.height = vvH + "px";
        W.style.bottom = "auto";
        W.classList.toggle("lr-kb-open", isKbOpen);

        if (isKbOpen && !_wasKbOpen) {
            requestAnimationFrame(() => {
                const active = document.activeElement;
                if (active && active.closest && active.closest("#lr-lead-step-card")) {
                    active.scrollIntoView({ block: "center", behavior: "smooth" });
                } else if (G) {
                    G.scrollTop = G.scrollHeight;
                }
            });
        } else if (!isKbOpen && _wasKbOpen) {
            if (_scrollReplyToStartEl && G.contains(_scrollReplyToStartEl)) {
                requestAnimationFrame(() => {
                    G.scrollTop = Math.max(0, _scrollReplyToStartEl.offsetTop - 16);
                });
            }
        }
        _wasKbOpen = isKbOpen;
    }

    if (window.visualViewport) {
        window.visualViewport.addEventListener("resize", _syncMobileViewport);
        window.visualViewport.addEventListener("scroll", _syncMobileViewport);
    }
    window.addEventListener("resize", () => {
        if (!_wasKbOpen && _isMobileView()) {
            _baseViewportH = (window.visualViewport ? window.visualViewport.height : window.innerHeight) || window.innerHeight;
        }
        _syncMobileViewport();
    });
    window.addEventListener("orientationchange", () => {
        setTimeout(() => {
            _baseViewportH = (window.visualViewport ? window.visualViewport.height : window.innerHeight) || window.innerHeight;
            _syncMobileViewport();
        }, 300);
    });
    W.addEventListener("focusin", () => {
        if (!_isMobileView()) return;
        setTimeout(_syncMobileViewport, 60);
        setTimeout(_syncMobileViewport, 260);
    });
    W.addEventListener("focusout", () => {
        if (!_isMobileView()) return;
        setTimeout(_syncMobileViewport, 80);
        setTimeout(_syncMobileViewport, 300);
    });
    G.addEventListener("touchstart", () => {
        _scrollReplyToStartEl = null;
    }, { passive: true });
    G.addEventListener("wheel", () => {
        _scrollReplyToStartEl = null;
    }, { passive: true });

    let _animTimer = null;
    let _isHovered = false;

    function _hasReducedMotion() {
        return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    }

    function _stopBtnAnimation() {
        if (_animTimer) {
            clearTimeout(_animTimer);
            _animTimer = null;
        }
        if (O) {
            O.classList.remove("lr-anim-flip-morph");
        }
    }

    function _playBtnAnimation() {
        if (oe || _isHovered || _hasReducedMotion()) return;
        if (!O) return;
        O.classList.remove("lr-anim-flip-morph");
        void O.offsetWidth;
        O.classList.add("lr-anim-flip-morph");
    }

    function _scheduleNextAnimation(delayMs) {
        if (_animTimer) {
            clearTimeout(_animTimer);
            _animTimer = null;
        }
        if (oe || _isHovered || _hasReducedMotion()) return;
        const delay = delayMs !== undefined ? delayMs : Math.floor(10000 + Math.random() * 2000);
        _animTimer = setTimeout(() => {
            _playBtnAnimation();
        }, delay);
    }

    if (O) {
        O.addEventListener("animationend", e => {
            if (e.target === O && e.animationName && e.animationName.indexOf("lr-btn-morph-cycle") !== -1) {
                O.classList.remove("lr-anim-flip-morph");
                _scheduleNextAnimation();
            }
        });

        O.addEventListener("mouseenter", () => {
            _isHovered = true;
            _stopBtnAnimation();
        });

        O.addEventListener("mouseleave", () => {
            _isHovered = false;
            if (!oe) {
                _scheduleNextAnimation();
            }
        });

        document.addEventListener("visibilitychange", () => {
            if (document.hidden) {
                _stopBtnAnimation();
            } else if (!oe && !_isHovered) {
                _scheduleNextAnimation();
            }
        });

        if (!_hasReducedMotion()) {
            setTimeout(() => {
                if (!oe && !_isHovered) {
                    _playBtnAnimation();
                }
            }, 1200);
        }
    }

    function de() {
        J.style.height = "auto";
        J.style.height = Math.min(J.scrollHeight, 120) + "px"
    }
    J.addEventListener("input", de);
    J.addEventListener("keydown", e => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            ye()
        }
    });
    U.onclick = ye;
    V.onclick = () => {
        if (!K.classList.contains("lr-show")) {
            K.classList.add("lr-show");
            _pushWidgetHistory("confirm");
        }
    };
    Q.onclick = () => {
        if (K.classList.contains("lr-show")) {
            K.classList.remove("lr-show");
            if (window.history && window.history.state && window.history.state.layer === "confirm") {
                _popWidgetHistory(1);
            }
        }
    };
    K.addEventListener("click", e => {
        if (e.target === K && K.classList.contains("lr-show")) {
            K.classList.remove("lr-show");
            if (window.history && window.history.state && window.history.state.layer === "confirm") {
                _popWidgetHistory(1);
            }
        }
    });
    let _isGenerating = false;
    let _msgQueue = [];
    let _generationId = 0;
    let _activeAbortController = null;

    ee.onclick = () => {
        K.classList.remove("lr-show");
        Ee = 0;
        if (_widgetHistoryDepth > 1) {
            _popWidgetHistory(_widgetHistoryDepth - 1);
        }
        _generationId++;
        if (_activeAbortController) {
            try {
                _activeAbortController.abort();
            } catch (err) {}
            _activeAbortController = null;
        }
        _isGenerating = false;
        _msgQueue = [];
        sessionStorage.removeItem("ranfie_chat_log");
        sessionStorage.removeItem("lead_offered");
        w = [];
        k = [];
        v = 0;
        y = false;
        $ = false;
        E.clear();
        alreadyShownSuggestions.clear();
        S = [];
        G.innerHTML = "";
        const e = document.createElement("div");
        e.className = "lr-spacer";
        G.appendChild(e);
        ie();
        y = true;
        xe(s, true);
        J.value = "";
        J.style.height = "38px"
    };

    function pe() {
        return Date.now();
    }

    function formatRelativeTime(val) {
        if (val === null || val === undefined || val === "") return "";
        if (typeof val === "string" && !/^\d{10,}$/.test(val.trim())) return val;
        const ts = Number(val);
        if (!Number.isFinite(ts)) return String(val);
        const now = new Date();
        const diffSec = Math.max(0, Math.floor((now.getTime() - ts) / 1000));
        if (diffSec < 60) return "Just now";
        const diffMin = Math.floor(diffSec / 60);
        if (diffMin === 1) return "1 min ago";
        if (diffMin < 60) return `${diffMin} mins ago`;
        const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
        const yesterdayStart = todayStart - 86400000;
        if (ts >= todayStart) {
            const diffHours = Math.floor(diffMin / 60);
            return diffHours === 1 ? "1 hour ago" : `${diffHours} hours ago`;
        }
        if (ts >= yesterdayStart) return "Yesterday";
        const sent = new Date(ts);
        const sentStart = new Date(sent.getFullYear(), sent.getMonth(), sent.getDate()).getTime();
        const diffDays = Math.floor((todayStart - sentStart) / 86400000);
        if (diffDays < 7) return `${diffDays} days ago`;
        return sent.toLocaleDateString([], { month: "short", day: "numeric" });
    }

    function renderTimestampHtml(val) {
        if (typeof val === "number" || (typeof val === "string" && /^\d{10,}$/.test(val.trim()))) {
            const ts = Number(val);
            return `<div class="lr-timestamp" data-ts="${ts}">${formatRelativeTime(ts)}</div>`;
        }
        return `<div class="lr-timestamp">${H(val || "")}</div>`;
    }

    function refreshTimestamps() {
        if (!G) return;
        G.querySelectorAll(".lr-timestamp[data-ts]").forEach(el => {
            const nextText = formatRelativeTime(el.getAttribute("data-ts"));
            if (el.textContent !== nextText) el.textContent = nextText;
        });
    }

    setInterval(refreshTimestamps, 15000);
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) refreshTimestamps();
    });

    function formatPoundPrices(str) {
        if (!str) return "";
        return String(str).replace(/([£$€])\s?(\d{4,})(\.\d{2})?/g, (match, sym, num, dec) => {
            const formatted = Number(num).toLocaleString("en-GB");
            return sym + formatted + (dec || "");
        });
    }

    function deDash(e) {
        if (!e) return "";
        let s = formatPoundPrices(e)
            .replace(/(\d[\d,.]*(?:am|pm)?)\s*[—–]\s*(\d[\d,.]*(?:am|pm)?)/gi, "$1 to $2")
            .replace(/\s*—\s*/g, ", ")
            .replace(/\s*–\s*/g, " - ");
        s = s.replace(/([£$€]\s?[\d,]+(?:\.\d{2})?)\s*(?:[-–—]|to)\s*([£$€]\s?[\d,]+(?:\.\d{2})?)/gi, "$1 – $2");
        return s;
    }

    function parsePriceLine(rawLine) {
        if (!rawLine) return null;
        let line = String(rawLine).replace(/<[^>]+>/g, "").replace(/\*\*|\*/g, "").trim();
        if (!line || line.includes("?")) return null;
        const isBullet = /^\s*[-*•]\s+/.test(line);
        line = line.replace(/^\s*[-*•]\s+/, "").trim();
        const priceExprRe = /((?:from\s+|starting\s+at\s+|starts\s+at\s+|approx\.?\s+|around\s+|about\s+)?[£$€]\s?[\d,]+(?:\.\d{2})?(?:\s*(?:to|[-–—])\s*[£$€]\s?[\d,]+(?:\.\d{2})?)?(?:\s*(?:\/|\s*per\s+)\s*(?:arch|month|tooth|visit|session|jaw))?)\s*\.?$/i;
        let label = "";
        let priceVal = "";
        const colonIdx = line.lastIndexOf(":");
        if (colonIdx > 0) {
            const left = line.slice(0, colonIdx).trim();
            const right = line.slice(colonIdx + 1).trim();
            const m = right.match(priceExprRe);
            if (m && right === m[0].trim()) {
                label = left;
                priceVal = m[1].trim();
            }
        }
        if (!priceVal) {
            const sepMatch = line.match(/^(.+?)\s+(?:[-–—]|costs?|is|are)\s+((?:from\s+|starting\s+at\s+|starts\s+at\s+)?[£$€]\s?[\d,]+(?:\.\d{2})?(?:\s*(?:to|[-–—])\s*[£$€]\s?[\d,]+(?:\.\d{2})?)?(?:\s*(?:\/|\s*per\s+)\s*(?:arch|month|tooth|visit|session|jaw))?)\s*\.?$/i);
            if (sepMatch) {
                label = sepMatch[1].trim();
                priceVal = sepMatch[2].trim();
            }
        }
        if (!label || !priceVal) return null;
        if (!isBullet && (label.split(/\s+/).length > 7 || /[.!]/.test(label))) return null;
        if (label.length < 2 || label.length > 70) return null;
        if (/^(yes|no|we|you|if|please|note|our|this|that|it|the\s+clinic|prices|for\s+more)\b/i.test(label) && !isBullet) return null;
        priceVal = priceVal.replace(/\bstarting\s+at\b|\bstarts\s+at\b/gi, "from");
        const rangeMatches = priceVal.match(/[£$€]\s?[\d,]+(?:\.\d{2})?/g);
        if (rangeMatches && rangeMatches.length >= 2) {
            priceVal = priceVal
                .replace(/^(?:from|approx\.?|around|about)\s+/i, "")
                .replace(/([£$€]\s?[\d,]+(?:\.\d{2})?)\s*(?:to|[-–—])\s*([£$€]\s?[\d,]+(?:\.\d{2})?)/i, "$1 – $2");
        }
        return `<div class="lr-price-card"><span class="lr-price-name">${H(label)}</span><span class="lr-price-val">${H(priceVal)}</span></div>`;
    }

    function me(e) {
        if (!e) return "";
        e = deDash(e);
        let t = e.replace(/Prices are a guide, final price after consultation\./gi, "").replace(/Prices are a guide\./gi, "").replace(/Final price after consultation\./gi, "");
        const n = t.split("\n");
        let r = [];
        let o = false;
        let l = [];
        let i = [];
        for (let e = 0; e < n.length; e++) {
            let t = n[e].trim();
            if (!t) continue;
            if (t.startsWith("|") && t.endsWith("|")) {
                if (o) {
                    if (t.match(/^\|[\s\-\|]+\|$/)) continue;
                    {
                        const e = t.split("|").filter(e => e.trim() !== "").map((e, t) => {
                            const n = i[t] || "";
                            return `<td data-label="${H(n)}">${H(e.trim())}</td>`
                        }).join("");
                        l.push(`<tr>${e}</tr>`)
                    }
                } else {
                    o = true;
                    l.push('<div class="lr-table-container"><table class="lr-table">');
                    i = t.split("|").filter(e => e.trim() !== "").map(e => e.trim());
                    l.push(`<thead><tr>${i.map(e=>`<th>${H(e)}</th>`).join("")}</tr></thead><tbody>`)
                }
                continue
            }
            if (o) {
                l.push("</tbody></table></div>");
                r.push(l.join(""));
                l = [];
                o = false
            }
            const priceCard = parsePriceLine(t);
            if (priceCard) {
                r.push(priceCard);
                continue;
            }
            t = t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
            t = t.replace(/([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9_-]+)/g, "<strong>$1</strong>").replace(/\b(0\d{2,4}[\s-]?\d{3,4}[\s-]?\d{3,4})\b/g, "<strong>$1</strong>");
            t = t.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (e, t, n) => `<a href="${j(n)}" target="_blank" rel="noopener noreferrer">${t}</a>`);
            t = t.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>").replace(/\*(.*?)\*/g, "<em>$1</em>");
            t = t.replace(/^\s*[-*]\s+(.*)$/gm, "<li>$1</li>");
            r.push(t + "<br>")
        }
        if (o) {
            l.push("</tbody></table></div>");
            r.push(l.join(""))
        }
        let a = r.join("");
        a = a.replace(/<\/li><br><li>/g, "</li><li>").replace(/(?:<li>.*?<\/li>)+/gs, e => `<ul>${e}</ul>`).replace(/<br><\/ul>/g, "</ul>").replace(/<ul><br>/g, "<ul>").replace(/<li><\/li>/g, "").replace(/<\/ul><br>/g, "</ul>").replace(/<\/div><br>/g, "</div>").replace(/<br><div class="lr-price-card">/g, '<div class="lr-price-card">').replace(/(<br>){2,}/g, "<br>").replace(/<br>$/, "");
        e.toLowerCase().includes("i don't have that information") && (a += `\n                <div class="lr-contact-actions">\n                    <a href="${j("tel:" + clinicPhone.replace(/\s+/g, ""))}" class="lr-contact-btn">📞 Call Clinic</a>\n                    <a href="${j("mailto:" + clinicEmail)}" class="lr-contact-btn">✉️ Email Clinic</a>\n                </div>\n            `);
        return a
    }

    function ge(e) {
        if (!e) return "";
        e = deDash(e);
        const n = e.split("\n");
        let r = [];
        for (let idx = 0; idx < n.length; idx++) {
            let raw = n[idx].trim();
            if (!raw) {
                if (r.length > 0 && r[r.length - 1] !== "<br>") r.push("<br>");
                continue;
            }
            const priceCard = parsePriceLine(raw);
            if (priceCard) {
                r.push(priceCard);
                continue;
            }
            let t = raw.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
            t = t.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
            t = t.replace(/\*(.*?)\*/g, "<em>$1</em>");
            t = t.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (e, t, n) => `<a href="${j(n)}" target="_blank" rel="noopener noreferrer">${t}</a>`);
            t.match(/^\s*[-*]\s+(.*)$/) ? r.push(t.replace(/^\s*[-*]\s+(.*)$/g, '<span class="lr-stream-bullet"></span>$1')) : r.push(t)
        }
        let o = r.join("<br>");
        o = o.replace(/<br><div class="lr-price-card">/g, '<div class="lr-price-card">').replace(/<\/div><br>/g, "</div>").replace(/(<br>){2,}/g, "<br>");
        return o
    }

    function he(e, t, n, r, o = false) {
        const roleClass = (e === "user" || e === "system") ? e : "bot";
        const l = roleClass === "bot" && r && r.length > 0;
        let cleanText = t;
        if (roleClass === "bot" && o) {
            cleanText = String(cleanText)
                .replace(/\s*Here is the booking link:\s*\[[^\]]*\]\([^)]*\)\.?\s*/gi, "\n")
                .replace(/\s*Here is the booking link:\s*https?:\/\/\S+\.?\s*/gi, "\n")
                .replace(/\s*(?:Would you like to book[^.!?\n]*\??|Want to book[^.!?\n]*\??|Shall I help you book[^.!?\n]*\??)\s*$/i, "")
                .trim();
        }
        let i = roleClass === "user" ? cleanText.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;") : me(cleanText);
        const a = roleClass === "bot" && (i.includes("lr-price-card") || i.includes("lr-table-container"));
        const endsWithBlock = /<\/div>\s*$/i.test(i);
        const padHtml = o ? "" : `<span class="lr-pad ${l?"lr-has-src":""}"></span>`;
        const textStyle = a ? (o ? 'style="width: 100%;"' : (endsWithBlock ? 'style="width: 100%; padding-bottom: 14px;"' : 'style="width: 100%;"')) : "";
        let s = `<div class="lr-msg-text" ${textStyle}>${i}${endsWithBlock ? "" : padHtml}</div>`;
        o && (s += '\n                <div class="lr-booking-prompt" id="lr-booking-prompt">\n                    <div class="lr-booking-text">Would you like to book a consultation for this?</div>\n                    <div class="lr-booking-actions">\n                        <button class="lr-btn-prompt-yes" onclick="handleBookingPrompt(\'yes\')">Request booking</button>\n                        <button class="lr-btn-prompt-no" onclick="handleBookingPrompt(\'no\')">No, thanks</button>\n                    </div>\n                </div>');
        s += '<div class="lr-msg-footer">';
        if (l) {
            const e = r.map(e => `<span>${H(e)}</span>`).join("");
            s += `<details class="lr-sources-details"><summary class="lr-sources-summary">Sources<svg class="lr-source-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg></summary><div class="lr-sources-list">${e}</div></details>`
        }
        return s + `${renderTimestampHtml(n)}</div>`
    }

    function renderEmergencyCardHtml(timeStr) {
        const isOpen = D();
        const cleanPhone = (clinicPhone || "").replace(/\s+/g, "");
        const clinicHref = cleanPhone ? j("tel:" + cleanPhone) : "#";
        const urgentHref = `tel:${H(emergencyCfg.urgent_number)}`;
        const emergencyHref = `tel:${H(emergencyCfg.number)}`;
        const phoneIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="width:14px;height:14px;flex-shrink:0;"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>';
        const crossIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="width:13px;height:13px;flex-shrink:0;"><rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 8v8M8 12h8"/></svg>';
        const alertIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="width:14px;height:14px;flex-shrink:0;"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>';
        const rawTitle = String(emergencyCfg.card_title || "Dental Emergency").replace(/^[\s\u26A0\uFE0F\uD83D\uDEA8]+/, "").trim() || "Dental Emergency";

        const mainBtn = isOpen
            ? `<a href="${clinicHref}" class="lr-em-card-btn lr-em-card-btn-main">${phoneIcon}<span>Call Clinic</span></a>`
            : `<a href="${urgentHref}" class="lr-em-card-btn lr-em-card-btn-main">${crossIcon}<span>${H(emergencyCfg.urgent_label)}</span></a>`;
        const subLeftBtn = isOpen
            ? `<a href="${urgentHref}" class="lr-em-card-btn lr-em-card-btn-sub">${crossIcon}<span>${H(emergencyCfg.urgent_label)}</span></a>`
            : `<a href="${clinicHref}" class="lr-em-card-btn lr-em-card-btn-sub">${phoneIcon}<span>Call Clinic</span></a>`;
        const subRightBtn = `<a href="${emergencyHref}" class="lr-em-card-btn lr-em-card-btn-999"><span>${H(emergencyCfg.number)}</span></a>`;

        return `<div class="lr-emergency-card">
            <div class="lr-emergency-title">${alertIcon}<span>${H(rawTitle)}</span></div>
            <div class="lr-emergency-text">${H(emergencyCfg.card_text)}</div>
            <div class="lr-emergency-buttons">
                ${mainBtn}
                <div class="lr-emergency-sub-row">
                    ${subLeftBtn}
                    ${subRightBtn}
                </div>
            </div>
        </div><div class="lr-msg-footer">${renderTimestampHtml(timeStr)}</div>`;
    }

    function ue(e, t, n, r = [], opts = {}) {
        const roleClass = (e === "user" || e === "system") ? e : "bot";
        const spacer = G.querySelector(".lr-spacer");
        if (roleClass === "system") {
            const row = document.createElement("div");
            row.className = "lr-system-msg-row";
            row.innerHTML = `<div class="lr-system-msg">${H(t)}</div>`;
            spacer ? G.insertBefore(row, spacer) : G.appendChild(row);
            return row
        }
        const o = document.createElement("div");
        o.className = "lr-msg-row " + roleClass;
        const l = roleClass === "user" ? "" : F;
        const isW = roleClass === "bot" && (t === s || (Array.isArray(w) && w.some(m => m.content === t && m.isWelcome)));
        if (opts && opts.isError) {
            o.innerHTML = l + `<div class="lr-msg bot"><div class="lr-msg-text" style="color:red;">${H(t)}<span class="lr-pad"></span></div><div class="lr-msg-footer">${renderTimestampHtml(n)}</div></div>`;
        } else if (opts && opts.emergency) {
            o.innerHTML = l + `<div class="lr-msg bot lr-msg-emergency">${renderEmergencyCardHtml(n)}</div>`;
        } else {
            o.innerHTML = l + `<div class="lr-msg ${roleClass}${isW ? " lr-welcome-msg" : ""}">${he(roleClass,t,n,r)}</div>`;
            roleClass === "bot" && t.includes("|") && o.querySelector(".lr-msg").classList.add("lr-has-table");
        }
        spacer ? G.insertBefore(o, spacer) : G.appendChild(o);
        return o
    }

    function be() {
        try {
            sessionStorage.setItem("ranfie_chat_log", JSON.stringify(w))
        } catch (err) {}
    }
    const fe = {
        "book appointment": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>',
        "treatment pricing": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 7c0-5.333-8-5.333-8 0"></path><path d="M10 7v14"></path><path d="M6 21h12"></path><path d="M6 13h10"></path></svg>',
        "emergency dentist": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M19 8h-2v3h-3v2h3v3h2v-3h3v-2h-3V8z"></path><path d="M12 22H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10"></path></svg>',
        "opening hours": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>',
        default: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>'
    };

    function renderInitialChips() {
        if (!a || a.length === 0 || document.getElementById("lr-initial-chips")) return;
        const container = document.createElement("div");
        container.className = "lr-quick-actions";
        container.id = "lr-initial-chips";
        a.forEach((label, idx) => {
            const btn = document.createElement("button");
            btn.className = "lr-action-chip";
            const lower = label.toLowerCase();
            const icon = fe[lower] || fe["default"];
            btn.innerHTML = `${icon} <span>${H(label)}</span>`;
            btn.onclick = () => {
                if (!ie()) {
                    showLimitReached();
                    return;
                }
                const chips = document.getElementById("lr-initial-chips");
                chips && chips.remove();
                if (lower === "book appointment") {
                    Be();
                    return;
                }
                J.value = label;
                ye();
            };
            container.appendChild(btn);
        });
        const spacer = G.querySelector(".lr-spacer");
        spacer ? G.insertBefore(container, spacer) : G.appendChild(container);
    }

    function xe(e, t = false) {
        const n = pe();
        w.push({
            role: "assistant",
            content: e,
            time: n,
            isWelcome: t
        });
        be();
        k = w.filter(e => e.role !== "system" && !e.isError && !e.isLimitNotice).map(e => ({
            role: e.role,
            content: e.content
        }));
        const r = document.createElement("div");
        r.className = "lr-msg-row bot";
        const o = document.createElement("div");
        o.className = "lr-msg bot" + (t ? " lr-welcome-msg" : "");
        o.innerHTML = '<div class="lr-skeleton-inner"><div class="lr-skeleton-line"></div><div class="lr-skeleton-line"></div><div class="lr-skeleton-line"></div></div>';
        r.innerHTML = F;
        r.appendChild(o);
        const l = G.querySelector(".lr-spacer");
        l ? G.insertBefore(r, l) : G.appendChild(r);
        setTimeout(() => {
            G.scrollTop = r.offsetTop - 20
        }, 20);
        setTimeout(() => {
            o.innerHTML = he("bot", e, n, []);
            if (t && a.length > 0) {
                renderInitialChips();
            }
        }, 300)
    }

    function ve() {
        G.innerHTML = "";
        const e = localStorage.getItem(NOTICE_STORAGE_KEY) === "true";
        const inputArea = document.getElementById("lr-input-area");
        if (e) {
            W.classList.remove("lr-consent-open");
            te.style.display = "none";
            if (inputArea) inputArea.style.display = "flex";
            we()
        } else {
            W.classList.add("lr-consent-open");
            te.style.display = "flex";
            if (inputArea) inputArea.style.display = "none";
            re.onclick = () => {
                localStorage.setItem(NOTICE_STORAGE_KEY, "true");
                te.style.opacity = "0";
                setTimeout(() => {
                    W.classList.remove("lr-consent-open");
                    te.style.display = "none";
                    if (inputArea) inputArea.style.display = "flex";
                    we()
                }, 250)
            }
        }
    }

    function we() {
        const e = sessionStorage.getItem("ranfie_chat_log");
        let parsed = null;
        if (e) {
            try {
                const candidate = JSON.parse(e);
                if (Array.isArray(candidate) && candidate.length > 0) {
                    parsed = candidate;
                }
            } catch (err) {
                try {
                    sessionStorage.removeItem("ranfie_chat_log");
                } catch (removeErr) {}
            }
        }
        if (parsed) {
            w = parsed;
            k = w.filter(e => e.role !== "system" && !e.isError && !e.isLimitNotice).map(e => ({
                role: e.role,
                content: e.content
            }));
            v = w.filter(e => e.role === "user").length;
            const t = document.createElement("div");
            t.className = "lr-spacer";
            G.appendChild(t);
            w.forEach(e => {
                if (e.isLimitNotice) {
                    const data = getLimitData();
                    const resetInfo = formatResetTime(data.resetAt || getNextResetTime());
                    renderLimitNoticeDOM(resetInfo, e.time);
                } else {
                    ue(e.role, e.content, e.time, e.sources || [], {
                        isError: !!e.isError,
                        emergency: !!e.emergency
                    });
                }
            });
            if (v === 0 && !isLimitReached()) {
                renderInitialChips();
            }
            G.scrollTop = G.scrollHeight;
            if (isLimitReached()) {
                applyLimitDisabledState();
                const data = getLimitData();
                scheduleAutoUnlock(data.resetAt);
            } else {
                ie();
            }
        } else {
            const r = document.createElement("div");
            r.className = "lr-spacer";
            G.appendChild(r);
            w = [];
            if (isLimitReached()) {
                showLimitReached();
            } else {
                ie();
                y = true;
                xe(s, true);
            }
        }
    }
    ve();
    let _detailsPromptTimer = null;
    const _clearDetailsPrompt = () => {
        if (_detailsPromptTimer) {
            clearTimeout(_detailsPromptTimer);
            _detailsPromptTimer = null;
        }
        if (X) {
            X.classList.remove("lr-details-prompt");
            X.classList.remove("lr-hint-visible");
        }
    };
    const _triggerDetailsPrompt = () => {
        if (!X) return;
        if (_detailsPromptTimer) {
            clearTimeout(_detailsPromptTimer);
        }
        if (!X.classList.contains("lr-details-prompt")) {
            X.classList.add("lr-details-prompt");
        }
        _detailsPromptTimer = setTimeout(() => {
            if (X) X.classList.remove("lr-details-prompt");
            _detailsPromptTimer = null;
        }, 4000);
    };
    X.onclick = () => {
        _clearDetailsPrompt();
        _openBookingOrForm()
    };
    let _hd = null;
    X.addEventListener("touchstart", () => {
        X.classList.add("lr-holding")
    }, {
        passive: true
    });
    const _ch = () => {
        if (_hd) clearTimeout(_hd);
        _hd = setTimeout(() => {
            X.classList.remove("lr-holding")
        }, 1000)
    };
    X.addEventListener("touchend", _ch, {
        passive: true
    });
    X.addEventListener("touchcancel", _ch, {
        passive: true
    });
    X.addEventListener("pointerdown", () => {
        X.classList.add("lr-holding")
    });
    X.addEventListener("pointerup", _ch);
    X.addEventListener("pointercancel", _ch);
    X.addEventListener("pointerleave", _ch);
    let _inputTapped = false;
    try {
        _inputTapped = !!sessionStorage.getItem("ranfie_input_tapped")
    } catch (e) {}
    if (!_inputTapped) {
        J.classList.add("lr-input-glow")
    }
    const _stopInputGlow = () => {
        if (J.classList.contains("lr-input-glow")) {
            J.classList.remove("lr-input-glow");
            try {
                sessionStorage.setItem("ranfie_input_tapped", "1")
            } catch (e) {}
        }
    };
    J.addEventListener("focus", () => {
        _stopInputGlow();
        _triggerDetailsPrompt();
    });
    J.addEventListener("click", _triggerDetailsPrompt);
    J.addEventListener("touchstart", _stopInputGlow, {
        passive: true
    });
    J.addEventListener("pointerdown", _stopInputGlow);
    const _inputHints = [
        "Ask about treatments or prices...",
        "Ask about opening hours...",
        "Ask about dental emergencies...",
        "Ask a dental question..."
    ];
    let _currHintIdx = 0;
    if (!J.disabled && !J.value.length) {
        J.placeholder = _inputHints[0];
    }
    setInterval(() => {
        if (J.disabled || J.value.length > 0) return;
        _currHintIdx = (_currHintIdx + 1) % _inputHints.length;
        J.classList.add("lr-hint-fade");
        setTimeout(() => {
            if (!J.disabled && !J.value.length) {
                J.placeholder = _inputHints[_currHintIdx];
            }
            J.classList.remove("lr-hint-fade");
        }, 380);
    }, 3800);

    document.addEventListener("visibilitychange", () => {
        if (!document.hidden && J.disabled && J.placeholder === "Chat limit reached") {
            checkAndUnlockChat();
        }
    });

    setInterval(() => {
        if (J.disabled && J.placeholder === "Chat limit reached") {
            checkAndUnlockChat();
        }
    }, 2000);

    function ke(e, t, n) {
        if (!t || !Array.isArray(t) || t.length === 0) return;
        const o = e.querySelector(".lr-suggestions-container");
        o && o.remove();
        let r = t.filter(e => typeof e === "string" && e.trim().length > 0 && !alreadyShownSuggestions.has(e.toLowerCase().trim()) && !E.has(e.toLowerCase().trim()));
        if (r.length < 1) return;
        r = r.slice(0, 2);
        const l = document.createElement("div");
        l.className = "lr-suggestions-container";
        r.forEach(e => {
            alreadyShownSuggestions.add(e.toLowerCase().trim());
            const t = document.createElement("button");
            t.className = "lr-suggestion-btn";
            t.innerHTML = `<span>${H(e)}</span> ${L}`;
            t.onclick = () => {
                if (!ie()) {
                    showLimitReached();
                    return;
                }
                l.remove();
                alreadyShownSuggestions.add(e.toLowerCase().trim());
                E.add(e.toLowerCase().trim());
                J.value = e;
                ye()
            };
            l.appendChild(t)
        });
        e.appendChild(l)
    }
    function _finishGeneration(genId) {
        if (genId !== _generationId) return;
        _activeAbortController = null;
        _isGenerating = false;
        if (_msgQueue.length > 0) {
            if (!ie()) {
                _msgQueue.forEach(item => item.rowEl && item.rowEl.remove());
                _msgQueue = [];
                showLimitReached();
                return;
            }
            const nextItem = _msgQueue.shift();
            _processMessage(nextItem);
        } else {
            ie();
        }
    }

    function ye() {
        if (!ie()) {
            showLimitReached();
            return;
        }
        const e = J.value.trim();
        if (!e) return;
        J.value = "";
        J.style.height = "38px";
        if (window.innerWidth <= 480) {
            J.blur();
            if (document.activeElement && typeof document.activeElement.blur === "function") {
                document.activeElement.blur();
            }
        }
        if (_isGenerating) {
            const rowEl = ue("user", e, "Queued");
            _msgQueue.push({ text: e, rowEl });
            setTimeout(() => {
                G.scrollTop = G.scrollHeight;
            }, 30);
            return;
        }
        _processMessage({ text: e, rowEl: null });
    }

    async function _processMessage(item) {
        const e = item.text;
        const genId = _generationId;
        _isGenerating = true;
        _activeAbortController = typeof AbortController !== "undefined" ? new AbortController() : null;
        ae();
        E.add(e.toLowerCase().trim());
        document.querySelectorAll(".lr-suggestions-container").forEach(el => el.remove());
        const t = pe();
        const r = document.getElementById("lr-initial-chips");
        r && r.remove();
        let o = G.querySelector(".lr-spacer");
        o && o.remove();
        let i = item.rowEl;
        if (i) {
            const tsEl = i.querySelector(".lr-timestamp");
            if (tsEl) {
                tsEl.setAttribute("data-ts", String(t));
                tsEl.textContent = formatRelativeTime(t);
            }
            G.appendChild(i);
        } else {
            i = ue("user", e, t);
        }
        w.push({
            role: "user",
            content: e,
            time: t
        });
        be();
        _scrollReplyToStartEl = i;
        const a = document.getElementById("lr-messages");
        setTimeout(() => {
            if (_scrollReplyToStartEl === i) {
                a.scrollTop = Math.max(0, i.offsetTop - 16);
            }
        }, 50);
        setTimeout(() => {
            if (_scrollReplyToStartEl === i) {
                a.scrollTop = Math.max(0, i.offsetTop - 16);
            }
        }, 250);
        const s = document.createElement("div");
        s.className = "lr-msg-row bot";
        const c = document.createElement("div");
        c.className = "lr-msg bot";
        c.innerHTML = `
            <div class="lr-skeleton-inner">
                <div class="lr-agentic-status">${$e("Searching")} <span>Searching clinic docs...</span></div>
                <div class="lr-skeleton-line"></div>
                <div class="lr-skeleton-line"></div>
                <div class="lr-skeleton-line"></div>
            </div>`;
        s.innerHTML = F;
        s.appendChild(c);
        let d = document.createElement("div");
        d.className = "lr-spacer";
        G.appendChild(s);
        G.appendChild(d);
        let p = "";
        let m = [];
        let g = {
            emergency: false,
            booking_intent: false
        };
        let h = true;
        let u = false;
        let b = "";
        let f = [];
        let x = [];
        let v = false;
        let y = false;
        let T = null;

        let _lastTypeTs = 0;
        let _typeCarry = 0;

        function B(el) {
            if (v) return;
            v = true;
            _lastTypeTs = performance.now();
            _typeCarry = 0;
            function step(now) {
                if (genId !== _generationId || u) {
                    v = false;
                    return
                }
                if (x.length > 0) {
                    const dt = Math.min(50, Math.max(4, now - _lastTypeTs));
                    _lastTypeTs = now;
                    const rate = x.length > 100 ? Math.min(420, 140 + (x.length - 100) * 1.5) : 140;
                    _typeCarry += (dt / 1000) * rate;
                    const count = Math.min(x.length, Math.floor(_typeCarry));
                    if (count > 0) {
                        _typeCarry -= count;
                        b += x.splice(0, count).join("");
                        el && (el.innerHTML = ge(b))
                    }
                    requestAnimationFrame(step)
                } else {
                    v = false;
                    y && I()
                }
            }
            requestAnimationFrame(step)
        }

        function I() {
            if (genId !== _generationId) return;
            const t = pe();
            const n = p.trim() === "" ? `I'm sorry, I'm having trouble answering that right now. Please contact our clinic directly on ${clinicPhone} or email ${clinicEmail}.` : p;
            w.push({
                role: "assistant",
                content: n,
                time: t,
                sources: m,
                emergency: !!g.emergency
            });
            be();
            k = w.filter(e => e.role !== "system" && !e.isError && !e.isLimitNotice).map(e => ({
                role: e.role,
                content: e.content
            }));
            let r = false;
            const o = e.toLowerCase();
            const l = /price|cost|how much|fee|invisalign|whitening|implant|braces|veneer|check-up|checkup|hygiene|root canal|filling|crown|bridge/i.test(o);
            !l || n.includes("I don't have that information") || $ || g.emergency || g.booking_intent || (r = true);
            if (g.emergency) {
                c.classList.add("lr-msg-emergency");
                c.innerHTML = renderEmergencyCardHtml(t);
            } else {
                c.innerHTML = he("bot", n, t, m, r);
                n.includes("|") && c.classList.add("lr-has-table")
            }
            g.booking_intent ? S = f : !g.emergency && f.length > 0 && ke(c, f, r);
            if (isLimitReached()) {
                setTimeout(() => {
                    showLimitReached();
                }, 350);
            } else {
                ie();
            }
            const isBookingOrCallback = /\b(call\s*back|call\s+me(\s+back)?|request\s+a\s+call\s*back|speak\s+to\s+someone|leave\s+(my\s+)?details|contact\s+me|wanna\s+book|want\s+to\s+book|book\s+(an?\s+)?appointment|book\s+(a\s+)?visit|book\s+online|book\s+now|make\s+an?\s+appointment|schedule\s+an?\s+appointment)\b/i.test(e);

            if (_msgQueue.length === 0 && !g.emergency && !$ && (g.booking_intent || g.callback_intent || isBookingOrCallback)) {
                setTimeout(() => {
                    if (g.callback_intent && !g.booking_intent) Be();
                    else _openBookingOrForm();
                }, 400);
            }
            _finishGeneration(genId);
        }
        try {
            const fetchOpts = {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-Auth-Token": l
                },
                body: JSON.stringify({
                    message: e,
                    history: k,
                    already_shown: Array.from(alreadyShownSuggestions)
                })
            };
            if (_activeAbortController) {
                fetchOpts.signal = _activeAbortController.signal;
            }
            const t = await fetch(n, fetchOpts);
            if (genId !== _generationId) return;
            if (!t.ok) {
                if (t.status === 429) {
                    s && s.remove();
                    const retryAfter = parseInt(t.headers.get("Retry-After") || "60", 10);
                    const resetAt = Date.now() + (retryAfter * 1000);
                    _msgQueue.forEach(item => item.rowEl && item.rowEl.remove());
                    _msgQueue = [];
                    _activeAbortController = null;
                    _isGenerating = false;
                    showLimitReached(resetAt);
                    return;
                }
                throw new Error("HTTP error")
            }
            const r = t.body.getReader();
            const o = new TextDecoder("utf-8");
            let i = "";
            for (;;) {
                const {
                    done: e,
                    value: t
                } = await r.read();
                if (genId !== _generationId) return;
                if (e) {
                    y = true;
                    break
                }
                i += o.decode(t, {
                    stream: true
                });
                const n = i.split("\n\n");
                i = n.pop();
                for (const e of n) {
                    if (!e.startsWith("data: ")) continue;
                    const t = e.slice(6).trim();
                    if (!t) continue;
                    const n = JSON.parse(t);
                    if (n.type === "meta") g = {
                        ...g,
                        ...n.data
                    };
                    else if (n.type === "sources") m = n.data;
                    else if (n.type === "suggestions") f = n.data;
                    else if (n.type === "status") h && !g.emergency && (c.innerHTML = `\n                                <div class="lr-skeleton-inner">\n                                    <div class="lr-agentic-status">${$e(n.data)} <span>${H(n.data)}</span></div>\n                                    <div class="lr-skeleton-line"></div>\n                                    <div class="lr-skeleton-line"></div>\n                                    <div class="lr-skeleton-line"></div>\n                                </div>`);
                    else if (n.type === "token") {
                        p += n.data;
                        if (g.emergency) continue;
                        if (h) {
                            c.innerHTML = '<div class="lr-msg-text" style="width: 100%;"><span class="lr-stream-text" style="white-space: pre-wrap; display: block; word-break: break-word;"></span></div>';
                            T = c.querySelector(".lr-stream-text");
                            h = false
                        }
                        if (p.includes("|") && !u) {
                            u = true;
                            c.innerHTML = `\n                                <div class="lr-skeleton-inner">\n                                    <div class="lr-agentic-status">${$e("Formulating")} <span>Formulating table...</span></div>\n                                    <div class="lr-skeleton-line"></div>\n                                    <div class="lr-skeleton-line"></div>\n                                    <div class="lr-skeleton-line"></div>\n                                </div>`;
                            x = []
                        }
                        if (!u) {
                            x.push(...Array.from(n.data));
                            B(T)
                        }
                    }
                }
            }
            v || I()
        } catch (err) {
            if (genId !== _generationId || (err && err.name === "AbortError")) return;
            console.error(err);
            const errTime = pe();
            const errText = `I'm sorry, I'm having trouble connecting right now. Please contact our clinic directly on ${clinicPhone} or email ${clinicEmail}.`;
            c.innerHTML = `<div class="lr-msg-text" style="color:red;">${errText}<span class="lr-pad"></span></div><div class="lr-msg-footer">${renderTimestampHtml(errTime)}</div>`;
            w.push({
                role: "assistant",
                content: errText,
                time: errTime,
                isError: true
            });
            be();
            _finishGeneration(genId);
        }
    }
    function _showBookingChoice(bookingLink) {
        const existing = document.getElementById("lr-booking-choice-card");
        existing && existing.remove();
        const row = document.createElement("div");
        row.className = "lr-msg-row bot";
        row.id = "lr-booking-choice-card";
        row.innerHTML = F + `<div class="lr-msg bot" style="max-width: 100%; width: 100%;"><div class="lr-booking-prompt" style="margin-top:0; padding-top:0; border-top:none; padding-bottom:0;"><div class="lr-booking-text">How would you like to book? You can book online or send a booking request and the clinic will confirm your time.</div><div class="lr-booking-actions"><a href="${j(bookingLink)}" target="_blank" rel="noopener noreferrer" class="lr-btn-prompt-yes" style="text-decoration:none; text-align:center; display:inline-flex; align-items:center; justify-content:center;" onclick="dismissBookingChoice()">Book online</a><button type="button" class="lr-btn-prompt-no" onclick="chooseClinicContact()">Ask the clinic to contact me</button></div></div></div>`;
        const spacer = G.querySelector(".lr-spacer");
        spacer ? G.insertBefore(row, spacer) : G.appendChild(row);
        G.scrollTop = row.offsetTop - 20;
    }
    window.dismissBookingChoice = () => {
        const existing = document.getElementById("lr-booking-choice-card");
        existing && existing.remove();
    };
    window.chooseClinicContact = () => {
        window.dismissBookingChoice();
        Be();
    };
    function _openBookingOrForm() {
        const bookingLink = (g || "").trim();
        if (bookingLink && /^https?:\/\//i.test(bookingLink)) {
            _showBookingChoice(bookingLink);
        } else {
            Be();
        }
    }
    window.handleBookingPrompt = e => {
        const t = document.getElementById("lr-booking-prompt");
        t && t.remove();
        e === "yes" && _openBookingOrForm();
    };

    function $e(e) {
        if (e.includes("Analyzing")) return '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"></path></svg>';
        if (e.includes("Searching")) return '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>';
        return '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"></path><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path></svg>'
    }
    let Ee = 0;
    let Se = {};
    let Te = null;

    function Be() {
        if ($) return;
        if (Ee === 0) _pushWidgetHistory("form");
        Ee = 1;
        Se = {};
        Te = null;
        xe("Let's get your booking request started, the clinic will contact you to confirm your appointment time. What's your first name?");
        setTimeout(() => {
            Ie("name")
        }, 600)
    }
    window.cancelLeadFlow = fromPopstate => {
        const e = document.getElementById("lr-lead-step-card");
        e && e.remove();
        Ee = 0;
        Se = {};
        Te = null;
        if (fromPopstate !== true && _widgetHistoryDepth > 1) {
            _popWidgetHistory(1);
        }
        xe("No problem. I'm here if you need anything else.");
        setTimeout(() => {
            if (S && S.length > 0) {
                const e = document.querySelectorAll(".lr-msg-row.bot");
                const t = e[e.length - 1];
                const n = t.querySelector(".lr-msg.bot");
                if (n) {
                    ke(n, S, false);
                    G.scrollTop = n.offsetTop - 20
                }
            }
        }, 600)
    };
    window.skipNoteStep = () => {
        const e = document.getElementById("lr-lead-step-card");
        e && e.remove();
        Se.note = "";
        if (Te) {
            Te = null;
            xe("Got it. Here is your updated summary.");
            setTimeout(() => Ie("review"), 600);
            return
        }
        const t = pe();
        ue("user", "Skipped", t);
        w.push({
            role: "user",
            content: "Skipped",
            time: t
        });
        Ee = 6;
        xe("Please review your details and confirm below.");
        setTimeout(() => Ie("review"), 600)
    };
    window.selectContactMethod = m => {
        Se.contactMethod = m;
        const inp = document.getElementById("lr-contact-method");
        if (inp) inp.value = m;
        document.querySelectorAll(".lr-contact-chip").forEach(c => {
            if (c.dataset.val === m) c.classList.add("is-selected");
            else c.classList.remove("is-selected");
        });
        toggleContactInput(m);
    };
    let ke_treatments = [
        { val: "Invisalign", label: "Invisalign" },
        { val: "Whitening", label: "Teeth Whitening" },
        { val: "Veneers", label: "Veneers" },
        { val: "Implants", label: "Dental Implants" },
        { val: "Check-up", label: "Routine Check-up" },
        { val: "Other", label: "Other" }
    ];

    function getTreatmentLabel(val) {
        if (!val) return "";
        for (let item of ke_treatments) {
            if (item.val === val || item.label === val || item.val.toLowerCase() === String(val).toLowerCase() || item.label.toLowerCase() === String(val).toLowerCase()) {
                return item.label;
            }
        }
        return val;
    }

    function isTreatmentSelected(savedVal, optVal, optLabel) {
        if (!savedVal) return false;
        return savedVal === optVal || savedVal === optLabel || String(savedVal).toLowerCase() === String(optVal).toLowerCase() || String(savedVal).toLowerCase() === String(optLabel).toLowerCase();
    }

    window.toggleTreatmentPicker = function(event) {
        if (event) {
            event.preventDefault();
            event.stopPropagation();
        }
        if (document.activeElement && typeof document.activeElement.blur === "function") {
            document.activeElement.blur();
        }
        const menu = document.getElementById("lr-treatment-menu");
        const backdrop = document.getElementById("lr-treatment-backdrop");
        const trigger = document.getElementById("lr-treatment-trigger");
        if (!menu) return;
        const isOpen = menu.classList.contains("is-open");
        if (isOpen) {
            window.closeTreatmentPicker();
        } else {
            menu.classList.add("is-open");
            backdrop && backdrop.classList.add("is-open");
            trigger && trigger.classList.add("is-open");
            trigger && trigger.setAttribute("aria-expanded", "true");
            _pushWidgetHistory("picker");
        }
    };

    window.closeTreatmentPicker = function(fromPopstate) {
        const menu = document.getElementById("lr-treatment-menu");
        const backdrop = document.getElementById("lr-treatment-backdrop");
        const trigger = document.getElementById("lr-treatment-trigger");
        const wasOpen = !!(menu && menu.classList.contains("is-open"));
        if (menu) menu.classList.remove("is-open");
        if (backdrop) backdrop.classList.remove("is-open");
        if (trigger) {
            trigger.classList.remove("is-open");
            trigger.setAttribute("aria-expanded", "false");
        }
        if (wasOpen && fromPopstate !== true && window.history && window.history.state && window.history.state.layer === "picker") {
            _popWidgetHistory(1);
        }
    };

    window.selectTreatment = function(val, label) {
        Se.treatment = val || "";
        const input = document.getElementById("lr-treatment");
        if (input) input.value = val || "";
        const labelSpan = document.getElementById("lr-treatment-label");
        if (labelSpan) {
            const displayLabel = val ? (label || val) : "Treatment...";
            labelSpan.textContent = displayLabel;
            if (val) {
                labelSpan.classList.add("has-value");
            } else {
                labelSpan.classList.remove("has-value");
            }
        }
        document.querySelectorAll(".lr-treatment-option").forEach(opt => {
            const optVal = opt.getAttribute("data-val") || "";
            if (isTreatmentSelected(val, optVal, opt.querySelector(".lr-treatment-option-name") ? opt.querySelector(".lr-treatment-option-name").textContent : "")) {
                opt.classList.add("is-selected");
            } else if (!val && !optVal) {
                opt.classList.add("is-selected");
            } else {
                opt.classList.remove("is-selected");
            }
        });
        window.closeTreatmentPicker();
    };

    document.addEventListener("click", function(event) {
        const wrap = document.getElementById("lr-treatment-wrap");
        if (wrap && !wrap.contains(event.target)) {
            window.closeTreatmentPicker();
        }
    });
    window.selectTimeframe = u => {
        Se.urgency = u;
        const inp = document.getElementById("lr-urgency");
        if (inp) inp.value = u;
        const err = document.getElementById("lr-step-error");
        if (err) err.classList.remove("lr-show");
        document.querySelectorAll(".lr-timeframe-chip").forEach(c => {
            if (c.dataset.val === u) c.classList.add("is-selected");
            else c.classList.remove("is-selected");
        });
        const b = document.getElementById("lr-emergency-box");
        if (b) b.style.display = (u === "Emergency" ? "block" : "none");
    };
    window.toggleContactInput = e => {
        const t = document.getElementById("lr-contact-value");
        if (!t) return;
        if (e === "Email") {
            t.type = "email";
            t.placeholder = "you@example.com"
        } else {
            t.type = "tel";
            t.placeholder = "07123 456789"
        }
        if (window.innerWidth > 480) t.focus()
    };

    function Ie(e, t = "") {
        const n = document.getElementById("lr-lead-step-card");
        n && n.remove();
        const r = document.createElement("div");
        r.className = "lr-msg-row bot";
        r.id = "lr-lead-step-card";
        let o = '<div class="lr-step-card">';
        if (e === "name") o += `\n                <div class="lr-error-text" id="lr-step-error">Please enter your name.</div>\n                <input type="text" id="lr-step-input" class="lr-step-input" placeholder="First Name" value="${H(t)}" onkeypress="if(event.key==='Enter') submitNextStep()">\n                <div class="lr-step-actions">\n                    <button class="lr-step-btn lr-btn-next" onclick="submitNextStep()">Next</button>\n                    <button class="lr-step-btn lr-btn-skip" onclick="cancelLeadFlow()">Cancel</button>\n                </div>`;
        else if (e === "contact") {
            const e = t || "Call";
            const n = Se.contactValue || "";
            const r = e === "Email" ? "email" : "tel";
            const l = e === "Email" ? "you@example.com" : "07123 456789";
            o += `\n                <div class="lr-error-text" id="lr-step-error">Please enter your contact details.</div>\n                <input type="hidden" id="lr-contact-method" value="${H(e)}">\n                <div class="lr-choice-grid">\n                    <button type="button" class="lr-choice-chip lr-contact-chip ${e==='Call'?'is-selected':''}" data-val="Call" onclick="selectContactMethod('Call')">📞 Phone Call</button>\n                    <button type="button" class="lr-choice-chip lr-contact-chip ${e==='SMS'?'is-selected':''}" data-val="SMS" onclick="selectContactMethod('SMS')">💬 Text (SMS)</button>\n                    <button type="button" class="lr-choice-chip lr-contact-chip ${e==='WhatsApp'?'is-selected':''}" data-val="WhatsApp" onclick="selectContactMethod('WhatsApp')">🟢 WhatsApp</button>\n                    <button type="button" class="lr-choice-chip lr-contact-chip ${e==='Email'?'is-selected':''}" data-val="Email" onclick="selectContactMethod('Email')">✉️ Email</button>\n                </div>\n                <input type="${r}" id="lr-contact-value" class="lr-step-input" placeholder="${l}" value="${H(n)}" onkeypress="if(event.key==='Enter') submitNextStep()">\n                <div class="lr-step-actions">\n                    <button class="lr-step-btn lr-btn-next" onclick="submitNextStep()">Next</button>\n                    <button class="lr-step-btn lr-btn-skip" onclick="cancelLeadFlow()">Cancel</button>\n                </div>`
        } else if (e === "treatment") {
            if (document.activeElement && typeof document.activeElement.blur === "function") {
                document.activeElement.blur();
            }
            const curLabel = getTreatmentLabel(Se.treatment) || "";
            let optionsHtml = `<button type="button" class="lr-treatment-option ${!Se.treatment?'is-selected':''}" data-val="" onclick="selectTreatment('', 'Treatment...')">
                <span class="lr-treatment-option-name">None / Not sure yet</span>
                <span class="lr-treatment-check"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;"><polyline points="20 6 9 17 4 12"></polyline></svg></span>
            </button>`;
            ke_treatments.forEach(t => {
                const isSel = isTreatmentSelected(Se.treatment, t.val, t.label);
                optionsHtml += `<button type="button" class="lr-treatment-option ${isSel?'is-selected':''}" data-val="${t.val}" onclick="selectTreatment('${t.val}', '${t.label}')">
                    <span class="lr-treatment-option-name">${t.label}</span>
                    <span class="lr-treatment-check"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;"><polyline points="20 6 9 17 4 12"></polyline></svg></span>
                </button>`;
            });

            o += `\n                <div class="lr-error-text" id="lr-step-error">Please select your timeframe.</div>
                <div class="lr-custom-select-wrap" id="lr-treatment-wrap">
                    <button type="button" class="lr-step-input lr-custom-select-trigger" id="lr-treatment-trigger" aria-haspopup="listbox" aria-expanded="false" onclick="toggleTreatmentPicker(event)">
                        <span class="lr-custom-select-label ${curLabel?'has-value':''}" id="lr-treatment-label">${curLabel ? H(curLabel) : 'Treatment...'}</span>
                        <svg class="lr-custom-select-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
                    </button>
                    <input type="hidden" id="lr-treatment" value="${H(Se.treatment||'')}">
                    <div class="lr-treatment-backdrop" id="lr-treatment-backdrop" onclick="closeTreatmentPicker()"></div>
                    <div class="lr-treatment-picker-menu" id="lr-treatment-menu" role="listbox">
                        <div class="lr-picker-handle"></div>
                        <div class="lr-picker-header">
                            <span class="lr-picker-title">Select Treatment</span>
                            <button type="button" class="lr-picker-close-btn" onclick="closeTreatmentPicker()" aria-label="Close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
                        </div>
                        <div class="lr-treatment-options-list">
                            ${optionsHtml}
                        </div>
                    </div>
                </div>
                <input type="hidden" id="lr-urgency" value="${H(Se.urgency||'')}">
                <div class="lr-choice-grid">
                    <button type="button" class="lr-choice-chip lr-timeframe-chip ${Se.urgency==='Emergency'?'is-selected':''}" data-val="Emergency" onclick="selectTimeframe('Emergency')"><span class="lr-dot-red"></span> Emergency</button>
                    <button type="button" class="lr-choice-chip lr-timeframe-chip ${Se.urgency==='This week'?'is-selected':''}" data-val="This week" onclick="selectTimeframe('This week')"><span class="lr-dot-amber"></span> This week</button>
                    <button type="button" class="lr-choice-chip lr-timeframe-chip ${Se.urgency==='Next few weeks'?'is-selected':''}" data-val="Next few weeks" onclick="selectTimeframe('Next few weeks')"><span class="lr-dot-green"></span> Next few weeks</button>
                    <button type="button" class="lr-choice-chip lr-timeframe-chip ${Se.urgency==='Just researching'?'is-selected':''}" data-val="Just researching" onclick="selectTimeframe('Just researching')"><span class="lr-dot-grey"></span> Just researching</button>
                </div>
                <div id="lr-emergency-box" class="lr-emergency-box" style="display:${Se.urgency==='Emergency'?'block':'none'};"><div style="font-size:12.5px; font-weight:700; color:#ef4444; margin-bottom:4px;">${H(emergencyCfg.form_title)}</div><div style="font-size:12px; line-height:1.4; opacity:0.85; margin-bottom:8px;">${H(emergencyCfg.form_text)}</div><div class="lr-emergency-actions"><a href="tel:${H(clinicPhone.replace(/\s+/g,''))}" class="lr-emergency-btn lr-emergency-call-btn" style="text-decoration:none;"><span class="lr-em-btn-top"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="width:14px;height:14px;flex-shrink:0;"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg><span>Call Clinic</span></span><span class="lr-em-btn-sub">${H(clinicPhone)}</span></a><a href="tel:${H(emergencyCfg.urgent_number)}" class="lr-emergency-btn lr-emergency-nhs-btn" style="text-decoration:none;"><span class="lr-em-btn-top"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="width:14px;height:14px;flex-shrink:0;"><rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 8v8M8 12h8"/></svg><span>${H(emergencyCfg.urgent_label)}</span></span><span class="lr-em-btn-sub">Urgent Advice</span></a></div><div class="lr-emergency-999-text"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="lr-emergency-999-icon"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg><span>${H(emergencyCfg.form_note)}</span></div></div>
                <div class="lr-step-actions">
                    <button class="lr-step-btn lr-btn-next" onclick="submitNextStep()">Next</button>
                    <button class="lr-step-btn lr-btn-skip" onclick="cancelLeadFlow()">Cancel</button>
                </div>`;
        } else if (e === "time") {
            const e = new Date;
            const t = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
            let n = "";
            let r = "",
                l = "";
            if (Se.time && Se.time.includes("|")) {
                const e = Se.time.split("|");
                r = e[0];
                l = e[1]
            }
            for (let o = 1; o <= 3; o++) {
                let l = new Date(e);
                l.setDate(l.getDate() + o);
                let i = t[l.getDay()];
                let a = `${i} (${l.getDate()}/${l.getMonth()+1})`;
                n += `<option value="${a}" ${r===a?"selected":""}>${a}</option>`
            }
            const i = Se.customTime || "";
            o += `\n                <div class="lr-error-text" id="lr-step-error">Please select a day and time.</div>\n                <select id="lr-step-day" class="lr-step-input">${n}</select>\n                <select id="lr-step-time" class="lr-step-input">\n                    <option value="Morning" ${l==="Morning"?"selected":""}>Morning (8am - 12pm)</option>\n                    <option value="Afternoon" ${l==="Afternoon"?"selected":""}>Afternoon (12pm - 4pm)</option>\n                    <option value="Evening" ${l==="Evening"?"selected":""}>Evening (4pm - 6pm)</option>\n                </select>\n                <input type="text" id="lr-custom-time" class="lr-step-input" placeholder="Or type a specific time (e.g., Next Tuesday at 3pm)" value="${H(i)}">\n                <div class="lr-step-actions">\n                    <button class="lr-step-btn lr-btn-next" onclick="submitNextStep()">Next</button>\n                    <button class="lr-step-btn lr-btn-skip" onclick="cancelLeadFlow()">Cancel</button>\n                </div>`
        } else e === "note" ? o += `\n                <div class="lr-step-title" style="margin-bottom: 12px; font-weight: normal; font-size: 14px;">Anything else you'd like us to know?</div>\n                <textarea id="lr-note-input" class="lr-step-input" maxlength="250" placeholder="Optional: Allergies, nervous patient, accessibility needs..." rows="3">${H(t)}</textarea>\n                <div class="lr-step-actions">\n                    <button class="lr-step-btn lr-btn-skip" onclick="skipNoteStep()">Skip</button>\n                    <button class="lr-step-btn lr-btn-next" onclick="submitNextStep()">Next</button>\n                </div>` : e === "review" && (o += `\n                <div class="lr-step-title" style="margin-bottom: 16px;">Please review your booking request (the clinic will confirm your time):</div>\n                <div style="margin-bottom: 16px;">\n                    <div class="lr-review-row"><span class="lr-review-label">Name:</span> <span class="lr-review-value">${H(Se.name)}</span> <button class="lr-review-edit" onclick="editLeadField('name')">Edit</button></div>\n                    <div class="lr-review-row"><span class="lr-review-label">Contact:</span> <span class="lr-review-value">${H(Se.contactMethod)} - ${H(Se.contactValue)}</span> <button class="lr-review-edit" onclick="editLeadField('contact')">Edit</button></div>\n                    <div class="lr-review-row"><span class="lr-review-label">Treatment:</span> <span class="lr-review-value">${H(getTreatmentLabel(Se.treatment) || "None specified")}</span> <button class="lr-review-edit" onclick="editLeadField('treatment')">Edit</button></div>\n                    <div class="lr-review-row"><span class="lr-review-label">Urgency:</span> <span class="lr-review-value">${H(Se.urgency)}</span> <button class="lr-review-edit" onclick="editLeadField('urgency')">Edit</button></div>\n                    <div class="lr-review-row"><span class="lr-review-label">Time:</span> <span class="lr-review-value">${H(Se.time)}</span> <button class="lr-review-edit" onclick="editLeadField('time')">Edit</button></div>\n                    ${Se.note?`<div class="lr-review-row"><span class="lr-review-label">Note:</span> <span class="lr-review-value">${H(Se.note)}</span> <button class="lr-review-edit" onclick="editLeadField('note')">Edit</button></div>`:""}\n                </div>\n                <div class="lr-error-text" id="lr-step-error">You must agree to be contacted to proceed.</div>\n                <label style="display: flex; gap: 10px; align-items: flex-start; font-size: 13px; margin-bottom: 16px; cursor: pointer;">\n                    <input type="checkbox" id="lr-consent-checkbox" style="margin-top: 3px; accent-color: ${d};">\n                    <span>I agree to be contacted about my booking request. See our <a href="${j(h)}" target="_blank" rel="noopener noreferrer" class="lr-privacy-link" style="color: ${d}; text-decoration: underline;">Privacy Policy</a>.</span>\n                </label>\n                <div class="lr-step-actions">\n                    <button class="lr-step-btn lr-btn-next" onclick="submitNextStep()">Send Booking Request</button>\n                    <button class="lr-step-btn lr-btn-skip" onclick="cancelLeadFlow()">Cancel</button>\n                </div>`);
        o += "</div>";
        r.innerHTML = F + `<div class="lr-msg bot" style="max-width: 100%; width: 100%; padding: 0; background: transparent; border: none; box-shadow: none;">${o}</div>`;
        G.insertBefore(r, document.querySelector(".lr-spacer"));
        G.scrollTop = r.offsetTop - 20;
        const l = document.getElementById("lr-step-input") || document.getElementById("lr-contact-value") || document.getElementById("lr-step-day") || document.getElementById("lr-note-input");
        l && e !== "review" && window.innerWidth > 480 && setTimeout(() => {
            l.focus();
            l.tagName === "INPUT" && l.setSelectionRange(l.value.length, l.value.length)
        }, 100)
    }
    window.editLeadField = e => {
        Te = e;
        const t = document.getElementById("lr-lead-step-card");
        t && t.remove();
        if (e === "name") {
            xe("No problem. What's the correct first name?");
            setTimeout(() => Ie("name", Se.name), 600)
        } else if (e === "contact") {
            xe("No problem. How should we contact you?");
            setTimeout(() => Ie("contact", Se.contactMethod), 600)
        } else if (e === "treatment" || e === "urgency") {
            xe("No problem. Which treatment and timeframe?");
            setTimeout(() => Ie("treatment"), 600)
        } else if (e === "time") {
            xe("No problem. When would you like to come in?");
            setTimeout(() => Ie("time"), 600)
        } else if (e === "note") {
            xe("No problem. Anything you'd like us to know?");
            setTimeout(() => Ie("note", Se.note || ""), 600)
        }
    };
    window.submitNextStep = async () => {
        const e = document.getElementById("lr-step-error");
        let t = true;
        let n = Te || (Ee === 1 ? "name" : Ee === 2 ? "contact" : Ee === 3 ? "treatment" : Ee === 4 ? "time" : Ee === 5 ? "note" : "review");
        if (n === "name") {
            let e = document.getElementById("lr-step-input").value.trim();
            e ? Se.name = e : t = false
        } else if (n === "contact") {
            let e = document.getElementById("lr-contact-method").value;
            let n = document.getElementById("lr-contact-value").value.trim();
            if (n)
                if (e === "Email")
                    if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(n)) {
                        Se.contactMethod = e;
                        Se.contactValue = n;
                        Se.email = n;
                        Se.phone = null
                    } else t = false;
            else {
                const r = n.replace(/\D/g, "");
                if (r.length < 10 || r.length > 15) t = false;
                else {
                    Se.contactMethod = e;
                    Se.contactValue = n;
                    Se.phone = n;
                    Se.email = null
                }
            } else t = false
        } else if (n === "treatment") {
            let treatInp = document.getElementById("lr-treatment");
            let urgInp = document.getElementById("lr-urgency");
            let e = (treatInp ? treatInp.value : "") || Se.treatment || "";
            let n = (urgInp ? urgInp.value : "") || Se.urgency || "";
            if (n) {
                Se.treatment = e;
                Se.urgency = n;
            } else {
                t = false;
            }
        } else if (n === "time") {
            let e = document.getElementById("lr-step-day").value;
            let n = document.getElementById("lr-step-time").value;
            let r = document.getElementById("lr-custom-time").value.trim();
            r ? Se.time = `Custom: ${r}` : e && n ? Se.time = `${e} | ${n}` : t = false
        } else if (n === "note") {
            let e = document.getElementById("lr-note-input").value.trim();
            Se.note = e
        } else if (n === "review") {
            const e = document.getElementById("lr-consent-checkbox").checked;
            e || (t = false)
        }
        if (!t) {
            e && e.classList.add("lr-show");
            return
        }
        e && e.classList.remove("lr-show");
        const r = document.getElementById("lr-lead-step-card");
        r && r.remove();
        if (n !== "review") {
            const e = pe();
            let t = "";
            t = n === "contact" ? `${Se.contactMethod}: ${Se.contactValue}` : n === "treatment" ? (Se.treatment ? `${getTreatmentLabel(Se.treatment)} (${Se.urgency})` : `${Se.urgency}`) : n === "time" ? Se.time : n === "note" ? Se.note || "Skipped" : Se.name;
            ue("user", t, e);
            w.push({
                role: "user",
                content: t,
                time: e
            })
        }
        if (Te) {
            Te = null;
            xe("Got it. Here is your updated summary.");
            setTimeout(() => Ie("review"), 600)
        } else if (Ee === 1) {
            Ee = 2;
            xe(`Thanks, ${Se.name}. How should we contact you?`);
            setTimeout(() => Ie("contact"), 600)
        } else if (Ee === 2) {
            Ee = 3;
            xe("Got it. What treatment are you interested in, and what's your timeframe?");
            setTimeout(() => Ie("treatment"), 600)
        } else if (Ee === 3) {
            Ee = 4;
            xe("Almost done! What day and time would you prefer? (The clinic will confirm your exact time.)");
            setTimeout(() => Ie("time"), 600)
        } else if (Ee === 4) {
            Ee = 5;
            xe("Thanks! Anything else you'd like us to know?");
            setTimeout(() => Ie("note"), 600)
        } else if (Ee === 5) {
            Ee = 6;
            xe("Please review your booking request below, the clinic will contact you to confirm the time.");
            setTimeout(() => Ie("review"), 600)
        } else if (Ee === 6) {
            $ = true;
            Ee = 0;
            if (window.history && window.history.state && window.history.state.layer === "form") {
                _popWidgetHistory(1);
            }
            const successCard = document.createElement("div");
            successCard.className = "lr-success-card";
            successCard.innerHTML = `<div class="lr-success-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg></div><div class="lr-success-title">Booking request sent</div><div class="lr-success-text">Thank you, ${H(Se.name)}. This is a booking request for ${H(Se.time)}, and the clinic will contact you to confirm your appointment time.</div>`;
            setTimeout(() => {
                ke(successCard, S, false)
            }, 100);
            const row = document.createElement("div");
            row.className = "lr-msg-row bot";
            row.innerHTML = F + '<div class="lr-msg bot" style="max-width:100%; width:100%; padding:0; background:transparent; border:none; box-shadow:none;"></div>';
            row.querySelector(".lr-msg").appendChild(successCard);
            const spacer = G.querySelector(".lr-spacer");
            spacer ? G.insertBefore(row, spacer) : G.appendChild(row);
            G.scrollTop = row.offsetTop - 20;

            const patientType = `${Se.contactMethod} | ${Se.urgency} | ${u}`;
            fetch(o, {
                method: "POST",
                keepalive: true,
                headers: {
                    "Content-Type": "application/json",
                    "X-Auth-Token": l
                },
                body: JSON.stringify({
                    name: Se.name,
                    phone: Se.phone,
                    email: Se.email,
                    treatment: Se.treatment,
                    preferred_time: Se.time,
                    patient_type: patientType,
                    note: Se.note || null,
                    consent_given: true,
                    consent_version: CONSENT_VERSION
                })
            }).then(res => {
                if (!res.ok) throw new Error("Lead submission failed");
            }).catch(err => {
                console.error("Lead submission error:", err);
            });
        }
    }
})();