/// <reference types="@workadventure/iframe-api-typings" />
import { bootstrapExtra } from "@workadventure/scripting-api-extra";

WA.onInit()
    .then(() => bootstrapExtra())
    .catch((e) => console.error(e));

export {};
