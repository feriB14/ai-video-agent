import { loadFont as loadAnton } from "@remotion/google-fonts/Anton";
import { loadFont as loadBebas } from "@remotion/google-fonts/BebasNeue";
import { loadFont as loadMont  } from "@remotion/google-fonts/Montserrat";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadPopp  } from "@remotion/google-fonts/Poppins";
import { loadFont as loadPlay  } from "@remotion/google-fonts/PlayfairDisplay";

export const FONT_MAP: Record<string, string> = {
  "Anton":            loadAnton("normal", {}).fontFamily,
  "Bebas Neue":       loadBebas("normal", {}).fontFamily,
  "Montserrat":       loadMont("normal",  {}).fontFamily,
  "Inter":            loadInter("normal", {}).fontFamily,
  "Poppins":          loadPopp("normal",  {}).fontFamily,
  "Playfair Display": loadPlay("normal",  {}).fontFamily,
};

export function fontHeading(name: string) { return FONT_MAP[name] || FONT_MAP["Anton"]; }
export function fontBody(name: string)    { return FONT_MAP[name] || FONT_MAP["Inter"]; }
