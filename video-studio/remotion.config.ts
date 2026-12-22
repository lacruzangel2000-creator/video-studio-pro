import {Config} from "@remotion/cli/config";

// Cloud no-GPU defaults (override via CLI when needed)
Config.setChromiumOpenGlRenderer("swangle");
Config.setConcurrency(1);
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);

