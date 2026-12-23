/// <reference types="@workadventure/iframe-api-typings" />
import { bootstrapExtra } from "@workadventure/scripting-api-extra";

const CITY = "Kenitra";
const COUNTRY = "Morocco";
const METHOD = 21; // Morocco, Ministry of Habous and Islamic Affairs

const PRAYERS: [string, string, string][] = [
    ["Fajr", "Fajr", "الفجر"],
    ["Dhuhr", "Dhuhr", "الظهر"],
    ["Asr", "Asr", "العصر"],
    ["Maghrib", "Maghrib", "المغرب"],
    ["Isha", "Isha", "العشاء"],
];

const STATUSES: Record<string, { label: string; ar: string; color: string }> = {
    available: { label: "Disponible", ar: "متاح", color: "#1b7f4b" },
    meeting: { label: "En entretien", ar: "في اجتماع", color: "#b0413e" },
    busy: { label: "Occupé", ar: "مشغول", color: "#c77d18" },
    prayer: { label: "En prière", ar: "في الصلاة", color: "#1f5f8b" },
    away: { label: "Absent", ar: "غائب", color: "#6b6b6b" },
};
const STATUS_ORDER = Object.keys(STATUSES);

const page = (path: string) => new URL(path, WA.room.mapURL).toString();
const isBureau = () => WA.room.mapURL.includes("bureau");

WA.onInit()
    .then(async () => {
        await bootstrapExtra();
        welcome();
        prayerButton();
        prayerTimes().catch((e) => console.error("prayer times", e));
        podium().catch((e) => console.error("podium", e));
        if (isBureau()) {
            cheykhStatus();
        }
    })
    .catch((e) => console.error(e));

function welcome() {
    let popup: ReturnType<typeof WA.ui.openPopup> | undefined;
    try {
        popup = WA.ui.openPopup(
            "welcomePopup",
            "السلام عليكم ورحمة الله\nBienvenue ! Approchez-vous de quelqu'un pour lui parler.",
            [{ label: "وعليكم السلام", className: "primary", callback: (p) => p.close() }],
        );
    } catch (e) {
        console.warn(e);
    }
    setTimeout(() => popup?.close(), 15000);
}

function prayerButton() {
    WA.ui.actionBar.addButton({
        id: "prayer-times",
        label: "🕌 Prières",
        callback: () => {
            WA.ui.modal.openModal({
                title: "Horaires de prière",
                src: page(`components/prayer-times.html?city=${CITY}&country=${COUNTRY}`),
                allowApi: false,
                allow: null,
                allowFullScreen: false,
                closable: true,
                position: "right",
            });
        },
    });
}

function nowInZone(timeZone: string): number {
    const parts = new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", minute: "2-digit", hour12: false })
        .formatToParts(new Date());
    const h = Number(parts.find((p) => p.type === "hour")?.value ?? 0) % 24;
    const m = Number(parts.find((p) => p.type === "minute")?.value ?? 0);
    return h * 60 + m;
}

const toMinutes = (hhmm: string) => {
    const [h, m] = hhmm.slice(0, 5).split(":").map(Number);
    return h * 60 + m;
};

async function prayerTimes() {
    const url = `https://api.aladhan.com/v1/timingsByCity?city=${CITY}&country=${COUNTRY}&method=${METHOD}`;
    let data = await (await fetch(url)).json();
    let timings: Record<string, string> = data.data.timings;
    let zone: string = data.data.meta.timezone;
    let day = new Date().toDateString();
    let announced = "";

    const next = () => {
        const now = nowInZone(zone);
        return PRAYERS.find(([key]) => toMinutes(timings[key]) > now) ?? PRAYERS[0];
    };
    const [key, fr, ar] = next();
    WA.ui.banner.openBanner({
        id: "prayer",
        text: `🕌 Prochaine prière : ${fr} ${ar} à ${timings[key].slice(0, 5)} (${CITY})`,
        bgColor: "#1b5e3b",
        textColor: "#ffffff",
        closable: true,
        timeToClose: 20000,
    });

    setInterval(async () => {
        if (new Date().toDateString() !== day) {
            data = await (await fetch(url)).json();
            timings = data.data.timings;
            zone = data.data.meta.timezone;
            day = new Date().toDateString();
        }
        const now = nowInZone(zone);
        for (const [k, name, nameAr] of PRAYERS) {
            if (toMinutes(timings[k]) === now && announced !== `${day}-${k}`) {
                announced = `${day}-${k}`;
                WA.sound.loadSound(page("sounds/chime.mp3")).play({ volume: 0.5, loop: false });
                WA.ui.banner.openBanner({
                    id: "prayer",
                    text: `🕌 C'est l'heure de ${name} - حان وقت صلاة ${nameAr}`,
                    bgColor: "#1f5f8b",
                    textColor: "#ffffff",
                    closable: true,
                    timeToClose: 120000,
                });
            }
        }
    }, 20000);
}

/**
 * Podium in the Cheykh's office. Every visitor joins one streaming space on arrival; whoever
 * stands on the podium streams camera, microphone and screen share to all of them.
 */
async function podium() {
    const space = await WA.spaces.joinSpace("cheykh-podium", "streaming", []);
    if (!isBureau()) {
        return;
    }
    const liveBanner = () =>
        WA.ui.banner.openBanner({
            id: "podium",
            text: "🎙️ Le Cheykh prend la parole - الشيخ يتكلم",
            bgColor: "#7a2e1f",
            textColor: "#ffffff",
            closable: true,
            timeToClose: 0,
        });
    if (WA.state.loadVariable("podiumLive") === true) {
        liveBanner();
    }
    WA.state.onVariableChange("podiumLive").subscribe((live) => {
        if (live === true) {
            liveBanner();
            WA.sound.loadSound(page("sounds/chime.mp3")).play({ volume: 0.4, loop: false });
        } else {
            WA.ui.banner.closeBanner();
        }
    });

    let hint: ReturnType<typeof WA.ui.displayActionMessage> | undefined;
    WA.room.area.onEnter("cheykh-podium").subscribe(() => {
        space.startStreaming();
        WA.state.saveVariable("podiumLive", true).catch(console.error);
        hint = WA.ui.displayActionMessage({
            message: "🎙️ Vous parlez à tout le bureau. Activez micro et caméra. Quittez l'estrade pour arrêter.",
            type: "message",
            callback: () => hint?.remove(),
        });
    });
    WA.room.area.onLeave("cheykh-podium").subscribe(() => {
        space.stopStreaming();
        WA.state.saveVariable("podiumLive", false).catch(console.error);
        hint?.remove();
        hint = undefined;
    });
}

function cheykhStatus() {
    const current = () => {
        const v = WA.state.loadVariable("cheykhStatus");
        return typeof v === "string" && v in STATUSES ? v : "available";
    };
    let action: ReturnType<typeof WA.ui.displayActionMessage> | undefined;
    const showAction = () => {
        action?.remove();
        const s = STATUSES[current()];
        action = WA.ui.displayActionMessage({
            message: `ESPACE : changer le statut affiché (actuel : ${s.label} - ${s.ar})`,
            callback: () => {
                const i = STATUS_ORDER.indexOf(current());
                WA.state.saveVariable("cheykhStatus", STATUS_ORDER[(i + 1) % STATUS_ORDER.length]).catch(console.error);
                setTimeout(showAction, 300);
            },
        });
    };
    WA.room.area.onEnter("cheykh-desk").subscribe(showAction);
    WA.room.area.onLeave("cheykh-desk").subscribe(() => {
        action?.remove();
        action = undefined;
    });

    let popup: ReturnType<typeof WA.ui.openPopup> | undefined;
    WA.room.area.onEnter("waiting-room").subscribe(() => {
        const s = STATUSES[current()];
        popup = WA.ui.openPopup(
            "cheykhStatusPopup",
            `Le Cheykh est : ${s.label} - ${s.ar}\nSonnez à la porte ou composez le code.`,
            [],
        );
    });
    WA.room.area.onLeave("waiting-room").subscribe(() => {
        popup?.close();
        popup = undefined;
    });
}

export {};
