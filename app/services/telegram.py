from typing import Any
from loguru import logger
import asyncio

try:
	from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
	from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
except ImportError:
	Bot = None
	Update = None
	InlineKeyboardButton = None
	InlineKeyboardMarkup = None
	Application = None
	CommandHandler = None
	CallbackQueryHandler = None
	ContextTypes = None

from app.core.config import settings


class TelegramService:
	"""Telegram bot service with interactive commands and buttons."""
	
	def __init__(self, bot_token: str | None = None) -> None:
		self.token = bot_token or settings.telegram_bot_token
		self.application: Application | None = None
		self._deploy_callbacks: dict[str, Any] = {}  # Store pending deploy actions
		
		if self.token and Application is not None:
			self.application = Application.builder().token(self.token).build()
			self._register_handlers()
	
	def _register_handlers(self) -> None:
		"""Register bot command and callback handlers."""
		if not self.application:
			return
		
		self.application.add_handler(CommandHandler("start", self._cmd_start))
		self.application.add_handler(CommandHandler("help", self._cmd_help))
		self.application.add_handler(CommandHandler("status", self._cmd_status))
		self.application.add_handler(CallbackQueryHandler(self._handle_callback))
	
	async def _cmd_start(self, update: Any, context: Any) -> None:
		"""Handle /start command."""
		if not update.message:
			return
		await update.message.reply_text(
			"🚀 *Localzet Deployer*\n\n"
			"Available commands:\n"
			"/help - Show this help\n"
			"/status - Check system status\n\n"
			"Use inline buttons in deployment notifications to control deployments.",
			parse_mode="Markdown",
		)
	
	async def _cmd_help(self, update: Any, context: Any) -> None:
		"""Handle /help command."""
		if not update.message:
			return
		await update.message.reply_text(
			"*Available Commands:*\n\n"
			"/start - Start the bot\n"
			"/help - Show this help\n"
			"/status - Check deployment system status\n\n"
			"When interactive mode is enabled, you'll receive notifications with buttons:\n"
			"✅ Approve - Confirm deployment\n"
			"❌ Cancel - Cancel deployment\n"
			"⏸️ Skip - Skip this deployment",
			parse_mode="Markdown",
		)
	
	async def _cmd_status(self, update: Any, context: Any) -> None:
		"""Handle /status command."""
		if not update.message:
			return
		from app.services.portainer import PortainerClient
		portainer = PortainerClient()
		portainer_status = "✅ Connected" if await portainer.ping() else "❌ Disconnected"
		await update.message.reply_text(
			f"✅ *System Status*\n\n"
			f"Deployer: Running\n"
			f"Portainer: {portainer_status}\n\n"
			f"Ready to process webhooks.",
			parse_mode="Markdown",
		)
	
	async def _handle_callback(self, update: Any, context: Any) -> None:
		"""Handle inline button callbacks."""
		if not update.callback_query:
			return
		
		query = update.callback_query
		await query.answer()
		
		data = query.data
		if not data:
			return
		
		# Parse callback data: action:build_id
		parts = data.split(":", 1)
		if len(parts) != 2:
			await query.edit_message_text("❌ Invalid callback data")
			return
		
		action, build_id = parts
		callback_info = self._deploy_callbacks.get(build_id)
		
		if action == "approve":
			if callback_info:
				await query.edit_message_text(f"✅ Deployment approved for build {build_id}")
				# Trigger callback function if provided
				if callback_info.get("on_approve"):
					await callback_info["on_approve"]()
			else:
				await query.edit_message_text("❌ Build not found or already processed")
		elif action == "cancel":
			if callback_info:
				await query.edit_message_text(f"❌ Deployment cancelled for build {build_id}")
				if callback_info.get("on_cancel"):
					await callback_info["on_cancel"]()
				del self._deploy_callbacks[build_id]
			else:
				await query.edit_message_text("⚠️ Build not found")
		elif action == "skip":
			if callback_info:
				await query.edit_message_text(f"⏸️ Deployment skipped for build {build_id}")
				if callback_info.get("on_skip"):
					await callback_info["on_skip"]()
				del self._deploy_callbacks[build_id]
			else:
				await query.edit_message_text("⚠️ Build not found")
	
	async def start_bot(self) -> None:
		"""Start the bot in background."""
		if self.application:
			await self.application.initialize()
			await self.application.start()
			await self.application.updater.start_polling()
			logger.info("Telegram bot started")
	
	async def stop_bot(self) -> None:
		"""Stop the bot."""
		if self.application:
			await self.application.updater.stop()
			await self.application.stop()
			await self.application.shutdown()
			logger.info("Telegram bot stopped")
	
	async def send_notification(
		self,
		text: str,
		chat_id: str | None = None,
		interactive: bool = False,
		build_id: str | None = None,
		on_approve: Any | None = None,
		on_cancel: Any | None = None,
		on_skip: Any | None = None,
		**kwargs: Any,
	) -> bool:
		"""
		Send notification message with optional interactive buttons.
		
		Args:
			text: Message text
			chat_id: Target chat ID
			interactive: Enable interactive buttons
			build_id: Build ID for callback tracking
			on_approve: Async function to call on approve
			on_cancel: Async function to call on cancel
			on_skip: Async function to call on skip
			**kwargs: Additional send_message kwargs
		
		Returns:
			True if sent successfully
		"""
		if not self.application or not (chat_id or settings.telegram_default_chat_id):
			logger.debug("Telegram not configured; message skipped")
			return False
		
		try:
			target_chat = chat_id or settings.telegram_default_chat_id
			
			reply_markup = None
			if interactive and build_id and InlineKeyboardButton and InlineKeyboardMarkup:
				# Store callback info
				self._deploy_callbacks[build_id] = {
					"on_approve": on_approve,
					"on_cancel": on_cancel,
					"on_skip": on_skip,
				}
				
				# Create inline keyboard
				keyboard = [
					[
						InlineKeyboardButton("✅ Approve", callback_data=f"approve:{build_id}"),
						InlineKeyboardButton("❌ Cancel", callback_data=f"cancel:{build_id}"),
					],
					[
						InlineKeyboardButton("⏸️ Skip", callback_data=f"skip:{build_id}"),
					],
				]
				reply_markup = InlineKeyboardMarkup(keyboard)
			
			await self.application.bot.send_message(
				chat_id=target_chat,
				text=text,
				reply_markup=reply_markup,
				parse_mode="Markdown",
				**kwargs,
			)
			return True
		except Exception as exc:
			logger.error("Telegram send failed: {}", exc)
			return False
	
	async def send_simple(self, text: str, chat_id: str | None = None, **kwargs: Any) -> bool:
		"""Send simple text message without buttons."""
		return await self.send_notification(text, chat_id, interactive=False, **kwargs)


# Global instance
_telegram_service: TelegramService | None = None


def get_telegram_service() -> TelegramService:
	"""Get global Telegram service instance."""
	global _telegram_service
	if _telegram_service is None:
		_telegram_service = TelegramService()
	return _telegram_service
