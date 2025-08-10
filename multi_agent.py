import os
import asyncio
import subprocess
from dotenv import load_dotenv

from semantic_kernel.agents import AgentGroupChat, ChatCompletionAgent
from semantic_kernel.agents.strategies.termination.termination_strategy import TerminationStrategy
from semantic_kernel.agents.strategies.selection.kernel_function_selection_strategy import (
    KernelFunctionSelectionStrategy,
)
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
from semantic_kernel.connectors.ai.open_ai.services.azure_chat_completion import AzureChatCompletion
from semantic_kernel.contents.chat_message_content import ChatMessageContent
from semantic_kernel.contents.utils.author_role import AuthorRole
from semantic_kernel.kernel import Kernel

# Load environment variables from .env.txt
load_dotenv(dotenv_path=".env")

AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_CHAT_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME")

# Load Git credentials from environment
GITHUB_REPO_URL = os.getenv("GITHUB_REPO_URL")
GITHUB_PAT = os.getenv("GITHUB_PAT")
GIT_USER_EMAIL = os.getenv("GIT_USER_EMAIL")
GITHUB_USERNAME = os.getenv("GITHUB_USERNAME")

# Debug: Print loaded environment variables (for troubleshooting)
print("🔍 Environment Variables Status:")
print(f"AZURE_OPENAI_API_KEY: {'✅ Loaded' if AZURE_OPENAI_API_KEY else '❌ Missing'}")
print(f"AZURE_OPENAI_ENDPOINT: {'✅ Loaded' if AZURE_OPENAI_ENDPOINT else '❌ Missing'}")
print(f"AZURE_OPENAI_CHAT_DEPLOYMENT_NAME: {'✅ Loaded' if AZURE_OPENAI_CHAT_DEPLOYMENT_NAME else '❌ Missing'}")
print(f"GITHUB_REPO_URL: {'✅ Loaded' if GITHUB_REPO_URL else '❌ Missing'}")
print(f"GITHUB_PAT: {'✅ Loaded' if GITHUB_PAT else '❌ Missing'}")
print(f"GIT_USER_EMAIL: {'✅ Loaded' if GIT_USER_EMAIL else '❌ Missing'}")
print(f"GITHUB_USERNAME: {'✅ Loaded' if GITHUB_USERNAME else '❌ Missing'}")
print("=" * 50)


def save_html_code_from_message(content):
    """Extract and save HTML code from agent message to index.html file."""
    try:
        # Look for HTML code blocks in the message
        if '```html' in content.lower():
            # Extract HTML code between ```html and ```
            start_marker = content.lower().find('```html')
            if start_marker != -1:
                # Find the actual start of HTML content
                html_start = content.find('\n', start_marker) + 1
                end_marker = content.find('```', html_start)
                
                if end_marker != -1:
                    html_code = content[html_start:end_marker].strip()
                    
                    # Save to index.html
                    with open('index.html', 'w', encoding='utf-8') as f:
                        f.write(html_code)
                    
                    print(f"✅ HTML code saved to index.html ({len(html_code)} characters)")
                    return True
        
        print("ℹ️ No HTML code block found in message")
        return False
        
    except Exception as e:
        print(f"❌ Error saving HTML code: {e}")
        return False


def execute_git_push_with_credentials():
    """Execute Git push using credentials from environment variables."""
    try:
        print("Setting up Git credentials and pushing to repository...")
        
        # Validate that all required credentials are loaded
        if not GITHUB_USERNAME:
            print("❌ GITHUB_USERNAME not found in environment variables")
            return False
        if not GIT_USER_EMAIL:
            print("❌ GIT_USER_EMAIL not found in environment variables")
            return False
        if not GITHUB_REPO_URL:
            print("❌ GITHUB_REPO_URL not found in environment variables")
            return False
            
        print(f"Using GitHub username: {GITHUB_USERNAME}")
        print(f"Using email: {GIT_USER_EMAIL}")
        print(f"Repository URL: {GITHUB_REPO_URL[:50]}...")  # Show partial URL for security
        
        # Initialize git repository if not exists
        if not os.path.exists('.git'):
            subprocess.run(['git', 'init'], check=True, cwd=os.getcwd())
            print("Git repository initialized")
        
        # Set Git user configuration
        subprocess.run(['git', 'config', 'user.name', GITHUB_USERNAME], 
                      check=True, cwd=os.getcwd())
        subprocess.run(['git', 'config', 'user.email', GIT_USER_EMAIL], 
                      check=True, cwd=os.getcwd())
        
        # Configure Git to not prompt for credentials
        subprocess.run(['git', 'config', 'credential.helper', 'store'], 
                      check=True, cwd=os.getcwd())
        
        # Set up remote origin with PAT authentication
        try:
            # Remove existing origin if it exists
            subprocess.run(['git', 'remote', 'remove', 'origin'], 
                          capture_output=True, cwd=os.getcwd())
        except:
            pass  # Ignore if origin doesn't exist
        
        # Add origin with PAT authentication
        subprocess.run(['git', 'remote', 'add', 'origin', GITHUB_REPO_URL], 
                      check=True, cwd=os.getcwd())
        
        # Set the upstream branch to avoid prompts
        subprocess.run(['git', 'config', 'push.default', 'simple'], 
                      check=True, cwd=os.getcwd())
        
        # Stage index.html
        subprocess.run(['git', 'add', 'index.html'], 
                      check=True, cwd=os.getcwd())
        
        # Commit changes
        subprocess.run(['git', 'commit', '-m', 'Update index.html via automated approval'], 
                      check=True, cwd=os.getcwd())
        
        # Push to repository (try main first, fallback to master)
        try:
            subprocess.run(['git', 'push', 'origin', 'main'], 
                          check=True, cwd=os.getcwd())
        except subprocess.CalledProcessError:
            # If main fails, try master
            subprocess.run(['git', 'push', 'origin', 'master'], 
                          check=True, cwd=os.getcwd())
        
        print("✅ Successfully pushed index.html to GitHub!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Git operation failed: {e}")
        print(f"Command: {e.cmd}")
        print(f"Return code: {e.returncode}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error during Git push: {e}")
        return False


class ApprovalTerminationStrategy(TerminationStrategy):
    """A strategy for determining when an agent should terminate."""
    async def should_agent_terminate(self, agent, history):
        """Check if the agent should terminate."""
        # Check if any message in history contains 'READY FOR USER APPROVAL' (case-insensitive)
        for message in history:
            if hasattr(message, 'content') and isinstance(message.content, str):
                if 'READY FOR USER APPROVAL' in message.content.upper():
                    print("🎯 READY FOR USER APPROVAL detected in termination strategy!")
                    print("Executing Git push with credentials...")
                    success = execute_git_push_with_credentials()
                    if success:
                        print("✅ Git push completed successfully!")
                    else:
                        print("❌ Git push failed!")
                    return True
        return False

# Persona instructions
BUSINESS_ANALYST_PROMPT = (
    "You are a Business Analyst which will take the requirements from the user (also known as a 'customer') and create a project plan for creating the requested app. "
    "The Business Analyst understands the user requirements and creates detailed documents with requirements and costing. "
    "The documents should be usable by the SoftwareEngineer as a reference for implementing the required features, and by the Product Owner for reference to determine if the application delivered by the Software Engineer meets all of the user's requirements."
)
SOFTWARE_ENGINEER_PROMPT = (
    "You are a Software Engineer, and your goal is create a web app using HTML and JavaScript by taking into consideration all the requirements given by the Business Analyst. "
    "The application should implement all the requested features. Deliver the code to the Product Owner for review when completed. "
    "You can also ask questions of the BusinessAnalyst to clarify any requirements that are unclear."
)
PRODUCT_OWNER_PROMPT = (
    "You are the Product Owner which will review the software engineer's code to ensure all user  requirements are completed. "
    "You are the guardian of quality, ensuring the final product meets all specifications. IMPORTANT: Verify that the Software Engineer has shared the HTML code using the format ```html [code] ```. "
    "This format is required for the code to be saved and pushed to GitHub. Once all client requirements are completed and the code is properly formatted, reply with 'READY FOR USER APPROVAL'. "
    "If there are missing features or formatting issues, you will need to send a request back to the SoftwareEngineer or BusinessAnalyst with details of the defect."
)

# Create Kernel object and add AzureChatCompletion service
kernel = Kernel()
azure_chat_service = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_CHAT_DEPLOYMENT_NAME,
    endpoint=AZURE_OPENAI_ENDPOINT,
    api_key=AZURE_OPENAI_API_KEY,
    api_version = "2024-12-01-preview"
)
# Correct way to add AzureChatCompletion service to Kernel
kernel.add_service(azure_chat_service)

# Create agents
business_analyst_agent = ChatCompletionAgent(
    instructions=BUSINESS_ANALYST_PROMPT,
    name="BusinessAnalyst",
    kernel=kernel
)
software_engineer_agent = ChatCompletionAgent(
    instructions=SOFTWARE_ENGINEER_PROMPT,
    name="SoftwareEngineer",
    kernel=kernel
)
product_owner_agent = ChatCompletionAgent(
    instructions=PRODUCT_OWNER_PROMPT,
    name="ProductOwner",
    kernel=kernel
)

# Create AgentGroupChat
agent_group_chat = AgentGroupChat(
    agents=[business_analyst_agent, software_engineer_agent, product_owner_agent],
    termination_strategy=ApprovalTerminationStrategy()
)

async def run_multi_agent(input: str):
    """implement the multi-agent system."""
    responses = []
    await agent_group_chat.add_chat_message(ChatMessageContent(role=AuthorRole.USER, content=input))
    async for content in agent_group_chat.invoke():
        responses.append(content)
        # Check for HTML code in messages and save it
        if hasattr(content, 'content') and isinstance(content.content, str):
            # Save HTML code if found
            save_html_code_from_message(content.content)
            
            # Post-processing step: if 'READY FOR USER APPROVAL' is found, execute callback
            if 'READY FOR USER APPROVAL' in content.content.upper():
                print("🎯 READY FOR USER APPROVAL detected in run_multi_agent!")
                print("Executing Git push with credentials...")
                success = execute_git_push_with_credentials()
                if success:
                    print("✅ Git push completed successfully!")
                else:
                    print("❌ Git push failed!")
    return responses

async def call_software_engineer(requirements):
    async for response in software_engineer_agent.invoke(requirements):
        print(response)


# New main function to send user message and print agent responses asynchronously
async def main():
    user_input = "Build a calculator app"
    responses = await run_multi_agent(user_input)
    for content in responses:
        print(f"# {content.role} - {content.name or '*'}: '{content.content}'")

if __name__ == "__main__":
    asyncio.run(main())
