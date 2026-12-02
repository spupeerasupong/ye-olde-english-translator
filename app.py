import streamlit as st
from google import genai
import pandas as pd
import json

st.title("Ye Olde English Translator")
st.subheader("Translate text to English from a specific decade!")
text = st.text_area("Enter text to translate", "Type here...")
year = st.slider("Select a decade", 1500, 2020, 2020, 10)

translation = ""

if st.button("Translate"):
    if not text.strip():
        st.warning("Please enter some text to translate.")
    else:
        try:
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
            prompt = (
                f"""
                Translate the following text to English, using language appropriate for the year {year}.
                Preserve as much of the tone as possible, but try to rephrase any invented/compound words (surround these with **text**). 
                Only return the translated text:
                {text}
                """
            )
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config={"temperature": 0},
            )
            translation = response.text
            st.subheader("Translation")
            st.write(translation)

            prompt_vocab = (
                f"""
                Here is an English text in the style of the year {year}:
                {translation}
                
                Do note that text **text** indicates a proper term/invented/compound word translated into that Era's language.
                Make a special explanation just for those, with the only definition being the original word, and the way you translated it.
                The original text was:
                {text}

                Provide a list of words or phrases that may be unfamiliar to a modern-day reader in the format of a JSON file with the following format:
                [
                    {{
                        "word": word,
                        "part_of_speech": abbreviated part of speech,
                        "definitions": [definition 1, definition 2, ...],
                        "example": example sentence, (may not be the same sentence as the translation)
                        "era": [decade from, decade to]
                    }}
                ]
                
                Do not put backticks around the JSON file. Only return the JSON file, nothing else.
                """
            )
            response_vocab = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt_vocab,
                config={"temperature": 0},
            )

            vocab_list = response_vocab.text
            
            df = pd.DataFrame(json.loads(vocab_list))

            st.subheader("Vocabulary List")

            rich_text_tab, table_tab = st.tabs(["Pretty List", "Table View"])

            rich_text_df = df.copy()

            rich_text_df["era"] = rich_text_df["era"].apply(
                lambda era: f"{era[0]} – {era[1]}"
                if isinstance(era, list) and len(era) >= 2
                else ""
            )

            df["era"] = df["era"].apply(
                lambda era: f"{era[0]} – {era[1]}"
                if isinstance(era, list) and len(era) >= 2
                else ""
            )

            df["definitions"] = df["definitions"].apply(
                lambda definitions: "\n".join(f"• {definition}" for definition in definitions)
                if isinstance(definitions, list)
                else str(definitions)
            )

            df = df[
                ["word", "part_of_speech", "definitions", "example", "era"]
            ]

            with table_tab:
                st.dataframe(
                    df,
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "word": st.column_config.TextColumn("Word", width="small"),
                        "part_of_speech": st.column_config.TextColumn("Type", width="small"),
                        "definitions": st.column_config.TextColumn("Definitions", width="medium"),
                        "example": st.column_config.TextColumn("Example", width="medium"),
                        "era": st.column_config.TextColumn("Era", width="small"),
                    },
                )

            with rich_text_tab:
                for _, row in rich_text_df.iterrows():
                    word = row.get("word", "")
                    part_of_speech = row.get("part_of_speech", "")
                    definitions = row.get("definitions", [])
                    example = row.get("example", "")

                    with st.expander(f"{word} ({part_of_speech})"):
                        st.markdown("**Definitions**")
                        if isinstance(definitions, list):
                            for definition in definitions:
                                st.markdown(f"- {definition}")
                        else:
                            st.markdown(str(definitions))

                        st.markdown("**Example**")
                        st.write(example)

                        st.markdown("**Era**")
                        st.write(row.get("era", ""))

        except Exception as error:
            st.error(f"Error: {error}")

st.text("Created by Supakorn Pupeerasupong (6941019022), with the help of Copilot")
