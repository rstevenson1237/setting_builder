/** The text of a file of the atlas, named from the atlas's own folder. The one place a module reads anything: osr-vtt's copy has its own. */
import { readFileSync } from 'node:fs';

export const source = (file: string): string => readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');
