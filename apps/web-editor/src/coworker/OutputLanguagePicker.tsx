export const outputLanguages = [
  ["auto", "Same as source"], ["en", "English"], ["bn", "বাংলা · Bangla"], ["hi", "हिन्दी · Hindi"],
  ["ar", "العربية · Arabic"], ["es", "Español · Spanish"], ["fr", "Français · French"], ["de", "Deutsch · German"],
  ["pt", "Português · Portuguese"], ["ur", "اردو · Urdu"], ["zh", "中文 · Chinese"], ["ja", "日本語 · Japanese"],
  ["ko", "한국어 · Korean"], ["it", "Italiano · Italian"], ["ru", "Русский · Russian"], ["id", "Bahasa Indonesia"],
  ["tr", "Türkçe · Turkish"], ["vi", "Tiếng Việt · Vietnamese"], ["ta", "தமிழ் · Tamil"], ["te", "తెలుగు · Telugu"],
  ["mr", "मराठी · Marathi"], ["ne", "नेपाली · Nepali"], ["fa", "فارسی · Persian"], ["he", "עברית · Hebrew"],
  ["th", "ไทย · Thai"], ["ms", "Bahasa Melayu"], ["nl", "Nederlands · Dutch"], ["pl", "Polski · Polish"],
  ["uk", "Українська · Ukrainian"], ["sv", "Svenska · Swedish"], ["sw", "Kiswahili · Swahili"], ["fil", "Filipino"],
];

const customLanguagePattern = "[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*";
const customLanguageTag = new RegExp(`^${customLanguagePattern}$`);

export function validCustomLanguageTag(tag: string) {
  return tag.length <= 35 && customLanguageTag.test(tag);
}

type Props = {
  choice: string;
  customTag: string;
  onChoice: (value: string) => void;
  onCustomTag: (value: string) => void;
  disabled?: boolean;
};

export default function OutputLanguagePicker({ choice, customTag, onChoice, onCustomTag, disabled }: Props) {
  return <>
    <label>Output language<select value={choice} disabled={disabled} onChange={event => onChoice(event.target.value)}>
      {outputLanguages.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
      <option value="custom">Another language</option>
    </select></label>
    {choice === "custom" && <label>Language code<input value={customTag} disabled={disabled}
      onChange={event => onCustomTag(event.target.value)} placeholder="For example, en-GB or si"
      pattern={customLanguagePattern} maxLength={35} required /></label>}
  </>;
}
