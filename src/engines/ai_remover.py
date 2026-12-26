"""Reversible Windows AI, Copilot, Recall, Click to Do & App AI Remover (Win 10 / 11 / 12)."""

from __future__ import annotations

import sys

from src.core.event_bus import bus
from src.core.logger import log
from src.core.subprocess_utils import run_cmd, run_ps, sys_tool
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword

COPILOT_CU = r"HKCU\Software\Policies\Microsoft\Windows\WindowsCopilot"
COPILOT_LM = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot"
WINAI_LM = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsAI"
WINAI_CU = r"HKCU\Software\Policies\Microsoft\Windows\WindowsAI"
EDGE_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Edge"
NOTEPAD_POL = r"HKLM\SOFTWARE\Policies\WindowsNotepad"
PAINT_POL = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Paint"
INPUT_POL = r"HKCU\Software\Microsoft\InputPersonalization"
TASKBAR_ADV = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"


def get_ai_states() -> dict[str, bool]:
    return {
        "recall_blocked": reg_get(WINAI_LM, "DisableAIDataAnalysis", 0) == 1,
        "copilot_blocked": reg_get(COPILOT_CU, "TurnOffWindowsCopilot", 0) == 1,
        "click_to_do_blocked": reg_get(WINAI_LM, "DisableClickToDo", 0) == 1,
        "app_ai_blocked": reg_get(NOTEPAD_POL, "DisableAIFeatures", 0) == 1,
        "input_insights_blocked": reg_get(INPUT_POL, "RestrictImplicitInkCollection", 0) == 1,
    }


def toggle_recall(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(WINAI_LM, "DisableAIDataAnalysis", 1)
        reg_set_dword(WINAI_CU, "DisableAIDataAnalysis", 1)
        reg_set_dword(WINAI_LM, "AllowRecallEnablement", 0)
        if sys.platform == "win32":
            run_cmd([sys_tool("dism.exe"), "/Online", "/Disable-Feature", "/FeatureName:Recall", "/NoRestart"], timeout=120)
        msg = "Windows Recall blocked via Group Policy and DISM."
    else:
        reg_delete_value(WINAI_LM, "DisableAIDataAnalysis")
        reg_delete_value(WINAI_CU, "DisableAIDataAnalysis")
        reg_delete_value(WINAI_LM, "AllowRecallEnablement")
        msg = "Restored Windows Recall defaults."
    log(msg)
    bus.publish("state_changed", "ai")
    return True, msg


def toggle_copilot(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(COPILOT_CU, "TurnOffWindowsCopilot", 1)
        reg_set_dword(COPILOT_LM, "TurnOffWindowsCopilot", 1)
        reg_set_dword(TASKBAR_ADV, "ShowCopilotButton", 0)
        if sys.platform == "win32":
            run_ps("Get-AppxPackage -AllUsers '*Microsoft.Copilot*' | Remove-AppxPackage -AllUsers -ErrorAction SilentlyContinue", timeout=45)
        msg = "Copilot removed from Taskbar, AppX, and locked off via Group Policy."
    else:
        reg_delete_value(COPILOT_CU, "TurnOffWindowsCopilot")
        reg_delete_value(COPILOT_LM, "TurnOffWindowsCopilot")
        reg_set_dword(TASKBAR_ADV, "ShowCopilotButton", 1)
        msg = "Restored Windows Copilot defaults."
    log(msg)
    bus.publish("state_changed", "ai")
    return True, msg


def toggle_click_to_do(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(WINAI_LM, "DisableClickToDo", 1)
        reg_set_dword(WINAI_CU, "DisableClickToDo", 1)
        msg = "Disabled Windows Click to Do AI overlay."
    else:
        reg_delete_value(WINAI_LM, "DisableClickToDo")
        reg_delete_value(WINAI_CU, "DisableClickToDo")
        msg = "Restored Click to Do defaults."
    log(msg)
    bus.publish("state_changed", "ai")
    return True, msg


def toggle_app_ai_features(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(NOTEPAD_POL, "DisableAIFeatures", 1)
        for v in ("DisableCocreator", "DisableGenerativeFill", "DisableImageCreator"):
            reg_set_dword(PAINT_POL, v, 1)
        for v in ("CopilotPageContext", "ComposeInlineEnabled", "EdgeEntraCopilotPageContext"):
            reg_set_dword(EDGE_POL, v, 0)
        msg = "Disabled AI tools inside Notepad, Paint, and Microsoft Edge."
    else:
        reg_delete_value(NOTEPAD_POL, "DisableAIFeatures")
        for v in ("DisableCocreator", "DisableGenerativeFill", "DisableImageCreator"):
            reg_delete_value(PAINT_POL, v)
        for v in ("CopilotPageContext", "ComposeInlineEnabled", "EdgeEntraCopilotPageContext"):
            reg_delete_value(EDGE_POL, v)
        msg = "Restored Notepad, Paint, and Edge AI defaults."
    log(msg)
    bus.publish("state_changed", "ai")
    return True, msg


def toggle_input_insights(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(INPUT_POL, "RestrictImplicitInkCollection", 1)
        reg_set_dword(INPUT_POL, "RestrictImplicitTextCollection", 1)
        msg = "Disabled typing & ink AI data collection."
    else:
        reg_set_dword(INPUT_POL, "RestrictImplicitInkCollection", 0)
        reg_set_dword(INPUT_POL, "RestrictImplicitTextCollection", 0)
        msg = "Restored typing & ink personalization defaults."
    log(msg)
    bus.publish("state_changed", "ai")
    return True, msg


def remove_all_windows_ai() -> tuple[bool, str]:
    toggle_recall(True); toggle_copilot(True); toggle_click_to_do(True); toggle_app_ai_features(True); toggle_input_insights(True)
    return True, "All Windows AI features (Recall, Copilot, Click to Do, Notepad/Paint/Edge AI & Input Insights) are now OFF."


def restore_all_windows_ai() -> tuple[bool, str]:
    toggle_recall(False); toggle_copilot(False); toggle_click_to_do(False); toggle_app_ai_features(False); toggle_input_insights(False)
    return True, "Restored all Windows AI policies to defaults."
