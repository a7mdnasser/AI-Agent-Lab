"""Streamlit web interface for the LangChain routing assistant."""

import streamlit as st

from main import assistant_chain


# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="AI Routing Assistant",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# Custom Styling
# --------------------------------------------------

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(
            135deg,
            #101827 0%,
            #17243a 55%,
            #20213c 100%
        );
    }

    .main-title {
        font-size: 2.5rem;
        font-weight: 800;
        text-align: center;
        background: linear-gradient(
            90deg,
            #60a5fa,
            #c084fc,
            #f472b6
        );
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 5px;
    }

    .subtitle {
        text-align: center;
        color: #aab8cc;
        font-size: 1rem;
        margin-bottom: 30px;
    }

    .info-card {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 14px;
        padding: 15px;
        margin-bottom: 10px;
    }

    [data-testid="stChatMessage"] {
        background: rgba(255,255,255,0.045);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 14px;
        padding: 12px;
    }

    [data-testid="stChatInput"] {
        border-color: #6478b9;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# Session State
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:

    st.title("🤖 AI Assistant")

    st.markdown("---")

    st.subheader("About the Project")

    st.write(
        "An intelligent assistant powered by "
        "LangChain and Ollama."
    )

    st.markdown("### Routing Categories")

    st.markdown(
        """
        **✈️ Travel**

        Travel planning and tourism requests.

        **🛠️ Support**

        Technical support and troubleshooting.

        **💡 Other**

        General questions and requests.
        """
    )

    st.markdown("---")

    st.caption("Model: qwen2.5:3b")

    if st.button(
        "🗑️ Clear Conversation",
        use_container_width=True
    ):
        st.session_state.messages = []
        st.rerun()


# --------------------------------------------------
# Main Header
# --------------------------------------------------

st.markdown(
    '<div class="main-title">AI Routing Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Ask anything. Let AI find the right path.'
    '</div>',
    unsafe_allow_html=True
)


# --------------------------------------------------
# Welcome Screen
# --------------------------------------------------

if not st.session_state.messages:

    st.markdown(
        """
        <div class="info-card">
            <h3 style="color:#c4b5fd;">Welcome! 👋</h3>
            <p style="color:#cbd5e1;">
                I'm your intelligent AI assistant.
                Send me a message and I'll automatically
                route your request to the appropriate handler.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### Try these examples")

    st.markdown(
        """
        - ✈️ Plan a 3-day trip to Paris.
        - 🛠️ How can I reset my password?
        - 💡 What is the tallest mountain in the world?
        """
    )


# --------------------------------------------------
# Display Chat History
# --------------------------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            st.caption(
                f"Routed to: {message['category'].upper()}"
            )


# --------------------------------------------------
# Chat Input and Response
# --------------------------------------------------

user_input = st.chat_input(
    "Type your message here..."
)


if user_input:

    # Display and save user message

    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    with st.chat_message("user"):
        st.markdown(user_input)

    # Generate AI response

    with st.chat_message("assistant"):

        with st.spinner("AI is thinking..."):

            try:

                result = assistant_chain.invoke(user_input)

                category = result["category"]
                response = result["response"]

                st.markdown(response)

                st.caption(
                    f"Routed to: {category.upper()}"
                )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": response,
                        "category": category
                    }
                )

            except Exception as error:

                st.error(
                    f"Something went wrong: {error}"
                )
