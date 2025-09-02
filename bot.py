
import os
import logging
from telegram import Update, InputFile
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

BOT_TOKEN = "8224598511:AAHQrWjHYShxE9yUGQfncoFa8hxZEVZhuWw"

WAITING_FILE, WAITING_DOMAIN = range(2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hi! Please send me the .txt file you want to search in.")
    return WAITING_FILE

async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    file = update.message.document
    if not file.file_name.endswith('.txt'):
        await update.message.reply_text("Please upload a valid .txt file.")
        return WAITING_FILE

    file_path = "user_file_" + str(update.message.from_user.id) + ".txt"
    new_file = await file.get_file()
    await new_file.download_to_drive(file_path)
    context.user_data['file_path'] = file_path

    await update.message.reply_text("Great! Now, please send me the domain you want to search for.")
    return WAITING_DOMAIN

async def handle_domain(update: Update, context: ContextTypes.DEFAULT_TYPE):
    domain = update.message.text.strip()
    file_path = context.user_data.get('file_path')

    if not file_path or not os.path.exists(file_path):
        await update.message.reply_text("File not found. Please restart with /start.")
        return ConversationHandler.END

    result_file = "results_" + str(update.message.from_user.id) + ".txt"

    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f_in, open(result_file, 'w', encoding='utf-8') as f_out:
        for line in f_in:
            if domain in line:
                f_out.write(line)

    if os.path.getsize(result_file) == 0:
        await update.message.reply_text("No results found for domain: " + domain)
    else:
        await update.message.reply_document(document=InputFile(result_file))

    os.remove(file_path)
    os.remove(result_file)
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Search cancelled.")
    return ConversationHandler.END

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            WAITING_FILE: [MessageHandler(filters.Document.ALL, handle_file)],
            WAITING_DOMAIN: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_domain)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )

    app.add_handler(conv_handler)
    app.run_webhook(listen="0.0.0.0", port=int(os.environ.get("PORT", 8000)))

if __name__ == "__main__":
    main()
