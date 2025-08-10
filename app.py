import streamlit as st
import asyncio
import logging
import subprocess
import os
from chat import process_message, reset_chat_history
from multi_agent import run_multi_agent


#Configure logging
logging.basicConfig(level=logging.INFO)

def initialize_git():
    """Initialize git repository if it doesn't exist"""
    try:
        if not os.path.exists('.git'):
            logging.info("Initializing Git repository...")
            subprocess.run(['git', 'init'], check=True, capture_output=True)
            
            # Configure git user from environment variables
            username = os.getenv('GITHUB_USERNAME', 'default-user')
            email = os.getenv('GIT_USER_EMAIL', 'default@example.com')
            
            subprocess.run(['git', 'config', 'user.name', username], check=True)
            subprocess.run(['git', 'config', 'user.email', email], check=True)
            
            logging.info("✅ Git repository initialized successfully")
        else:
            logging.info("Git repository already exists")
    except Exception as e:
        logging.error(f"❌ Git initialization error: {e}")

# Initialize Git at startup
initialize_git()

def configure_sidebar():
    """Configure the sidebar with navigation options"""
    if "selected_option" not in st.session_state:
        st.session_state.selected_option = "Multi-Agent"
    # if st.sidebar.button("💬 Chat"):
    #     st.session_state.selected_option = "Chat"
    if st.sidebar.button("🤖 Multi-Agent"):
        st.session_state.selected_option = "Multi-Agent"
        
    return st.session_state.selected_option


def render_chat_ui(title, on_submit):
    """Renders the chat UI"""
    col1, col2 = st.columns([3, 1])
    with col1:
        st.header(title)
    with col2:
        if st.button("➕ New Chat"):
            if title == "Chat":
                st.session_state.chat_history = []
                reset_chat_history()
            elif title == "Multi-Agent":
                st.session_state.multi_agent_history = []
  
    # Styling adjustments for the form
    st.markdown(
    """
    <style>
    div[data-testid="stForm"] {
        border: none; 
        padding: 0; 
        box-shadow: none;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
    #Chat input
    with st.form(key="chat_form", clear_on_submit=True):
        user_input = st.text_input( "Message Input", placeholder="Type a message...", key="user_input", label_visibility="collapsed")
        send_clicked = st.form_submit_button("Send")
        
        if send_clicked:
            on_submit(user_input)

def chat():
    """Chat functionality."""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    def on_chat_submit(user_input):
        if user_input:
            try:
                # Append user message to Chat history
                st.session_state.chat_history.append({"role": "user", "message": user_input})
                with st.spinner("Processing your request.."):
                    # Get assistant's response
                    assistant_response = asyncio.run(process_message(user_input))
                st.session_state.chat_history.append({"role": "assistant", "message": assistant_response})
            except Exception as e:
                logging.error(f"Error processing message: {e}")
                st.error("An error occurred while processing your message.")
        
    # Display chat history
        display_chat_history(st.session_state.chat_history)

    render_chat_ui("Chat", on_chat_submit)

def multi_agent():
    """Handles multi-agent system."""
    if "multi_agent_history" not in st.session_state:
        st.session_state.multi_agent_history = []

    def on_multi_agent_submit(user_input):
        if user_input:
            try:
                st.session_state.multi_agent_history.append({"role": "user", "message": user_input})
                with st.spinner("Agents are collaborating..."):
                    result = asyncio.run(run_multi_agent(user_input))
                    
                    # Fix: Handle the actual response format from run_multi_agent
                    if isinstance(result, list):
                        # If result is a list of response objects
                        for response in result:
                            try:
                                if hasattr(response, 'content') and hasattr(response, 'role'):
                                    role = getattr(response, 'role', 'assistant')
                                    name = getattr(response, 'name', '')
                                    content = response.content
                                    
                                    # Format the role display
                                    display_role = f"{role}" if not name else f"{name}"
                                    
                                    st.session_state.multi_agent_history.append({
                                        "role": display_role,
                                        "message": content
                                    })
                                else:
                                    # Fallback for unexpected response format
                                    st.session_state.multi_agent_history.append({
                                        "role": "assistant",
                                        "message": str(response)
                                    })
                            except Exception as resp_error:
                                logging.error(f"Error processing individual response: {resp_error}")
                                st.session_state.multi_agent_history.append({
                                    "role": "system",
                                    "message": f"Error processing response: {resp_error}"
                                })
                    
                    elif isinstance(result, dict) and "messages" in result:
                        # If result is a dictionary with messages key
                        for response in result["messages"]:
                            st.session_state.multi_agent_history.append({
                                "role": response.get("role", "assistant"),
                                "message": response.get("content", str(response))
                            })
                    
                    else:
                        # Fallback for any other format
                        st.session_state.multi_agent_history.append({
                            "role": "system",
                            "message": f"Unexpected response format: {type(result)}"
                        })

            except Exception as e:
                logging.error(f"Error in multi-agent system: {e}")
                st.error("An error occurred while processing the multi-agent request.")
        
    #Display multi-agent chat history
        display_chat_history(st.session_state.multi_agent_history)
        
    render_chat_ui("Multi-Agent", on_multi_agent_submit)


def display_chat_history(chat_history):
    """Display chat history."""
    with st.container():
        for chat in chat_history:
            if chat["role"] == "user":
                st.markdown(f"**User**: {chat['message']}")
            else:
                st.markdown(f"**{chat['role']}**: {chat['message']}")

def main():
    """Main function to run the app."""
    # st.set_page_config(page_title="AI Workshop", layout="wide")
    chosen_operation = configure_sidebar()
    st.markdown("<h2 style='text-align:center;'>Welcome to the AI Workshop for Developers</h2>", unsafe_allow_html=True)
    if chosen_operation == "Chat":
        chat()
    elif chosen_operation == "Multi-Agent":
        multi_agent()

if __name__ == "__main__":
    main()
