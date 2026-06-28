# WhatsApp Chat Analysis

An interactive Streamlit app for exploring exported WhatsApp chats. Upload a plain-text export and get a quick view of:

- total messages, words, media items, and links
- message activity over time
- busiest days and months
- a weekly heatmap
- most common words
- emoji usage

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Supported input

Export a WhatsApp chat as a plain text file and upload the `.txt` file in the sidebar.

The parser handles common export formats such as:

- `8/24/24, 10:43 PM - Name: message`
- `26/01/2024, 16:43 - Name: message`

## Tech Stack

- Streamlit
- Pandas
- Matplotlib
- Seaborn
- WordCloud
- urlextract

## Repository

https://github.com/habeebb21/whatsapp-chat-analysis
