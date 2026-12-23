import 'dotenv/config';
import { cpSync } from "node:fs";
import { defineConfig, Plugin } from "vite";
import { getMaps, getMapsOptimizers, getMapsScripts, LogLevel, OptimizeOptions } from "wa-map-optimizer-vite";

const maps = getMaps();

// The dev server serves the project root, so custom components and sounds live in root folders;
// copy them next to the maps in the build.
const copyRootFolders = (folders: string[]): Plugin => ({
    name: "copy-root-folders",
    closeBundle() {
        for (const folder of folders) {
            cpSync(folder, `dist/${folder}`, { recursive: true });
        }
    },
});

let optimizerOptions: OptimizeOptions = {
    logs: process.env.LOG_LEVEL && process.env.LOG_LEVEL in LogLevel ? LogLevel[process.env.LOG_LEVEL] : LogLevel.NORMAL,
};

if (process.env.TILESET_OPTIMIZATION && process.env.TILESET_OPTIMIZATION === "true") {
    const qualityMin = process.env.TILESET_OPTIMIZATION_QUALITY_MIN ? parseInt(process.env.TILESET_OPTIMIZATION_QUALITY_MIN) : 0.9;
    const qualityMax = process.env.TILESET_OPTIMIZATION_QUALITY_MAX ? parseInt(process.env.TILESET_OPTIMIZATION_QUALITY_MAX) : 1;

    optimizerOptions.output = {
        tileset: {
            compress: {
                quality: [qualityMin, qualityMax],
            }
        }
    }
}

export default defineConfig({
    base: "./",
    build: {
        sourcemap: true,
        rollupOptions: {
            input: {
                ...getMapsScripts(maps),
            },
        },
    },
    preview: {
        cors: true,
    },
    plugins: [
        ...getMapsOptimizers(maps, optimizerOptions),
        copyRootFolders(["components", "sounds", "tilesets"]),
    ],
});
