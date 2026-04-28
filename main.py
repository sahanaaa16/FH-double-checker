import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key="AIzaSyDx07D0qMSD-8FzElTn_L-yH5gDNOiSs_4")

# TODO: Replace with the actual file path from your friend
file_path = "document.sql"

# TODO: Replace with the actual table name and column name in the specific database
table_name = "ocr_table_name"
ocr_column_name = "ocr_column_name"

try:
    # 1. Read the input .sql dump into an in-memory database
    in_conn = sqlite3.connect(':memory:')
    with open(file_path, 'r', encoding='utf-8') as f:
        sql_script = f.read()
    in_conn.executescript(sql_script)

    # 2. Query the data into a Pandas dataframe
    df = pd.read_sql_query(f"SELECT * FROM {table_name}", in_conn)
    
    summaries = []

    for index, row in df.iterrows():
        # Access the OCR column
        full_doc = row[ocr_column_name]
        
        prompt = f"""
        Analyze the following OCR document originally written in Old French:
        
        {full_doc}
        
        Summarize the entire document IN ENGLISH into about 6 sentences. Your summary must specifically examine whether the language of the document uses literal or metaphorical language to describe slavery.
        """
        
        print(f"Analyzing document at index {index}...")
        
        # Uses Gemini 3.1 Pro for high quality reasoning
        response = client.models.generate_content(
            model="gemini-3.1-pro", 
            contents=prompt
        )
        
        summary = response.text
        summaries.append(summary)
        
        print(summary)
        print("-" * 80)
        
    # 3. Save the results as a one-column database and export to a .sql file
    summary_df = pd.DataFrame({'summary': summaries})
    
    out_conn = sqlite3.connect(':memory:')
    summary_df.to_sql("document_summaries", out_conn, index=False, if_exists="replace")
    
    with open("analyzed_documents.sql", "w", encoding="utf-8") as f:
        for line in out_conn.iterdump():
            f.write('%s\n' % line)
            
    in_conn.close()
    out_conn.close()
    
    print(f"\nSuccessfully saved {len(summaries)} summaries in English to analyzed_documents.sql!")

except FileNotFoundError:
    print(f"File '{file_path}' not found. Please update 'file_path', 'table_name', and 'ocr_column_name' once you receive the file.")
except sqlite3.OperationalError as e:
    print(f"Database error (make sure 'table_name' matches the SQL file): {e}")
except Exception as e:
    print(f"An error occurred: {e}")