/** Country name (as football data sources write it) -> ISO 3166-1 alpha-2, for flag emoji. Unknown names get no flag, never a wrong one. */
const ISO: Record<string, string> = {
  Afghanistan: "AF", Albania: "AL", Algeria: "DZ", Andorra: "AD", Angola: "AO", Argentina: "AR", Armenia: "AM", Aruba: "AW", Australia: "AU", Austria: "AT",
  Azerbaijan: "AZ", Bahrain: "BH", Bangladesh: "BD", Barbados: "BB", Belarus: "BY", Belgium: "BE", Belize: "BZ", Benin: "BJ", Bermuda: "BM", Bolivia: "BO",
  "Bosnia-Herzegovina": "BA", "Bosnia and Herzegovina": "BA", Botswana: "BW", Brazil: "BR", Bulgaria: "BG", "Burkina Faso": "BF", Burundi: "BI", Cambodia: "KH",
  Cameroon: "CM", Canada: "CA", "Cape Verde": "CV", "Cabo Verde": "CV", "Central African Republic": "CF", Chad: "TD", Chile: "CL", China: "CN", Colombia: "CO",
  Comoros: "KM", Congo: "CG", "DR Congo": "CD", "Costa Rica": "CR", "Cote d'Ivoire": "CI", "Côte d'Ivoire": "CI", Croatia: "HR", Cuba: "CU", Curacao: "CW", Curaçao: "CW",
  Cyprus: "CY", "Czech Republic": "CZ", Czechia: "CZ", Denmark: "DK", "Dominican Republic": "DO", Ecuador: "EC", Egypt: "EG", "El Salvador": "SV",
  "Equatorial Guinea": "GQ", Eritrea: "ER", Estonia: "EE", Eswatini: "SZ", Ethiopia: "ET", "Faroe Islands": "FO", Fiji: "FJ", Finland: "FI", France: "FR",
  Gabon: "GA", Gambia: "GM", Georgia: "GE", Germany: "DE", Ghana: "GH", Gibraltar: "GI", Greece: "GR", Grenada: "GD", Guadeloupe: "GP", Guatemala: "GT",
  Guinea: "GN", "Guinea-Bissau": "GW", Guyana: "GY", Haiti: "HT", Honduras: "HN", "Hong Kong": "HK", Hungary: "HU", Iceland: "IS", India: "IN", Indonesia: "ID",
  Iran: "IR", Iraq: "IQ", Ireland: "IE", Israel: "IL", Italy: "IT", Jamaica: "JM", Japan: "JP", Jordan: "JO", Kazakhstan: "KZ", Kenya: "KE", Kosovo: "XK",
  Kuwait: "KW", Kyrgyzstan: "KG", Latvia: "LV", Lebanon: "LB", Lesotho: "LS", Liberia: "LR", Libya: "LY", Liechtenstein: "LI", Lithuania: "LT", Luxembourg: "LU",
  Madagascar: "MG", Malawi: "MW", Malaysia: "MY", Mali: "ML", Malta: "MT", Martinique: "MQ", Mauritania: "MR", Mauritius: "MU", Mexico: "MX", Moldova: "MD",
  Monaco: "MC", Mongolia: "MN", Montenegro: "ME", Morocco: "MA", Mozambique: "MZ", Namibia: "NA", Nepal: "NP", Netherlands: "NL", "New Zealand": "NZ",
  Nicaragua: "NI", Niger: "NE", Nigeria: "NG", "North Macedonia": "MK", Norway: "NO", Oman: "OM", Pakistan: "PK", Palestine: "PS", Panama: "PA",
  "Papua New Guinea": "PG", Paraguay: "PY", Peru: "PE", Philippines: "PH", Poland: "PL", Portugal: "PT", "Puerto Rico": "PR", Qatar: "QA", Romania: "RO",
  Russia: "RU", Rwanda: "RW", "Saudi Arabia": "SA", Senegal: "SN", Serbia: "RS", "Sierra Leone": "SL", Singapore: "SG", Slovakia: "SK", Slovenia: "SI",
  Somalia: "SO", "South Africa": "ZA", "Korea, South": "KR", "South Korea": "KR", "Korea, North": "KP", "South Sudan": "SS", Spain: "ES", "Sri Lanka": "LK",
  Sudan: "SD", Suriname: "SR", Sweden: "SE", Switzerland: "CH", Syria: "SY", Tajikistan: "TJ", Tanzania: "TZ", Thailand: "TH", Togo: "TG",
  "Trinidad and Tobago": "TT", Tunisia: "TN", Turkey: "TR", Türkiye: "TR", Turkmenistan: "TM", Uganda: "UG", Ukraine: "UA", "United Arab Emirates": "AE",
  "United States": "US", Uruguay: "UY", Uzbekistan: "UZ", Venezuela: "VE", Vietnam: "VN", Zambia: "ZM", Zimbabwe: "ZW",
};
// Home nations have no ISO country code of their own: they use Unicode subdivision tag sequences.
const SUBDIVISION: Record<string, string> = { England: "gbeng", Scotland: "gbsct", Wales: "gbwls" };

const tag = (s: string) => "🏴" + [...s].map((c) => String.fromCodePoint(0xe0000 + c.charCodeAt(0))).join("") + String.fromCodePoint(0xe007f);

/** Flag emoji for a country name, or null if we do not recognise it. (Some Windows browsers draw the letters instead of a flag.) */
export function flagEmoji(country: string | null | undefined): string | null {
  if (!country) return null;
  const c = country.trim();
  if (SUBDIVISION[c]) return tag(SUBDIVISION[c]);
  const iso = ISO[c];
  return iso ? String.fromCodePoint(...[...iso].map((ch) => 0x1f1e6 + ch.charCodeAt(0) - 65)) : null;
}
