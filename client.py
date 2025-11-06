import requests
import pyautogui
import time
import sys
import base64
import io
from pywinauto.application import Application

# --- CONFIGURATION ---
BRAIN_API_URL ="https://intercept-brain-app.gentlewater-4d4424ac.westus2.azurecontainerapps.io/api/AgentPlanner"
app_connection = None
app_window = None

# --- 1. Get Command from User (Text) ---
def get_user_command():
    """Prompts the user for a text-based command."""
    print("\n--- Intercept Cua (v11 - Shortcut Expert) ---")
    main_goal = input("What is your main goal? \n> ")
    return main_goal.strip()

# --- 2. Observe and Think (NOW SENDS STATUS) ---
def get_next_step_from_brain(main_goal, last_action_status):
    """Captures the screen and asks the brain for the *next single step*."""
    
    screenshot = pyautogui.screenshot()
    buffer = io.BytesIO()
    screenshot.save(buffer, format="JPEG")
    screenshot_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    print(f"Thinking... (Last Status: {last_action_status})")
    try:
        payload = {
            "main_goal": main_goal,
            "screenshot": screenshot_base64,
            "last_action_status": last_action_status # Send feedback to brain
        }
        response = requests.post(BRAIN_API_URL, json=payload, timeout=30)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error from brain: {response.status_code}")
            print(response.text)
            return None
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to brain. Is it running? \nError: {e}")
        return None

# --- 3. Execute a Single Action (NOW RETURNS STATUS) ---
def execute_action(step):
    """Executes one action and returns a status string."""
    global app_connection, app_window
    
    if not step:
        return "Error: No action to execute."

    action = step.get("action").lower()
    print(f"  - Action: {action}")
    
    try:
        # --- Tool Set 1: General OS (pyautogui) ---
        if action == "search_app":
            value = step.get("value")
            print(f"    -> Searching for: {value}")
            pyautogui.hotkey('win', 's')
            time.sleep(0.5)
            pyautogui.write(value, interval=0.05)
            time.sleep(0.5)
            pyautogui.press('enter')
            time.sleep(2) 

        elif action == "press_key":
            value = step.get("value")
            print(f"    -> Pressing: {value}")
            # This handles multi-key shortcuts like "CTRL+S"
            keys = value.split('+')
            if len(keys) > 1:
                pyautogui.hotkey(*[k.lower() for k in keys])
            else:
                pyautogui.press(value.lower())
        
        elif action == "wait":
            value = step.get("value")
            print(f"    -> Waiting: {value}ms")
            time.sleep(int(value) / 1000.0)
        
        elif action == "finish":
            print("    -> Goal achieved.")
            return "FINISH" # Special status to stop the loop
            
        # --- Tool Set 2: Blind/Vision (pyautogui) ---
        elif action == "click_vision":
            x = int(step.get('x'))
            y = int(step.get('y'))
            print(f"    -> Clicking at {x}, {y}")
            pyautogui.click(x=x, y=y)
        
        elif action == "type_text":
            value = step.get('value')
            print(f"    -> Typing blindly: {value}")
            pyautogui.write(value, interval=0.05)

        # --- Tool Set 3: Robotic Hand (pywinauto) ---
        elif action == "connect_app":
            title = step.get("title")
            class_name = step.get("class_name")
            print(f"    -> Connecting to app with title='{title}' AND class_name='{class_name}'")
            app_connection = Application(backend="win32").connect(
                title=title, 
                class_name=class_name, 
                timeout=10
            )
            app_window = app_connection.window(title=title, class_name=class_name)
            app_window.set_focus()
            print("    -> Connected and focused.")
            
        elif action == "click_menu":
            if not app_window:
                return "Error: Not connected. Can't click menu."
            title = step.get("title")
            print(f"    -> Clicking menu: {title}")
            app_window.menu_select(title)
            
        elif action == "click_button":
            if not app_window:
                return "Error: Not connected. Can't click button."
            title = step.get("title")
            print(f"    -> Clicking button: {title}")
            app_window.child_window(title=title, control_type="Button").click_input() # Use click_input

        elif action == "type_control":
            if not app_window:
                return "Error: Not connected. Can't type."
            class_name = step.get("class_name")
            text = step.get("text")
            print(f"    -> Typing '{text}' into control with class: {class_name}")
            control = app_window.child_window(class_name=class_name)
            control.set_focus()
            control.type_keys(text, with_spaces=True)
            
    except Exception as e:
        error_message = f"Error executing {action}: {e}"
        print(f"  !! {error_message}")
        return error_message # Return the specific error!
    
    return "success" # Return success if no errors

# --- 4. Main Program (NOW WITH FEEDBACK LOOP) ---
def main():
    main_goal = get_user_command()
    if not main_goal:
        print("No goal provided. Exiting.")
        return

    print("Agent starting in 3 seconds... Switch to your target window.")
    time.sleep(3)

    last_action_status = "success" # Start with success

    while True:
        # 1. Observe & Think (Now sends status)
        brain_response = get_next_step_from_brain(main_goal, last_action_status)
        
        if not brain_response:
            print("Agent cannot think. Stopping.")
            break
            
        print(f"Reasoning: {brain_response.get('reasoning')}")
        
        # 2. Act
        action_to_perform = brain_response.get('action')
        # The hand executes and reports its status
        last_action_status = execute_action(action_to_perform)
        
        if last_action_status == "FINISH":
            print("Agent has finished. Stopping loop.")
            break
            
        time.sleep(2)

if __name__ == "__main__":
    main()