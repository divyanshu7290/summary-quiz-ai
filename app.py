import html  # Import html to safely escape the page title inside generated HTML
import os  # Import os to read environment variables when falling back to .env
import re  # Import re for pattern matching when converting LaTeX and Markdown to plain text
from pathlib import Path  # Import Path to build safe file paths across operating systems
from typing import Optional  # Import Optional for type hints compatible with all Python 3.x versions
from dotenv import load_dotenv  # Import load_dotenv to read API keys from the .env file
from google import genai  # Import the Google GenAI SDK to connect to Gemini models
from google.genai import types  # Import types to configure HTTP timeout and retry settings
from pypdf import PdfReader  # Import PdfReader to extract text from uploaded PDF files
import streamlit as st  # Import Streamlit to build the web app interface

project_dir = Path(__file__).resolve().parent  # Find the folder where this app.py file lives


def get_gemini_api_key() -> Optional[str]:  # Read GEMINI_API_KEY from st.secrets first, then local .env
    try:  # Safely check Streamlit Cloud secrets (may not exist during local runs)
        secret_key = st.secrets.get("GEMINI_API_KEY")  # Look up GEMINI_API_KEY in st.secrets
        if secret_key:  # Use the key from st.secrets if it exists and is not empty
            return str(secret_key)  # Return the secret API key as a string
    except Exception:  # Ignore missing secrets.toml errors when running locally
        pass  # Fall back to loading the key from a local .env file
    load_dotenv(project_dir / ".env")  # Load variables from the local .env file if present
    return os.getenv("GEMINI_API_KEY")  # Return GEMINI_API_KEY from environment variables (or None)

LATEX_SYMBOLS = {  # Map common LaTeX commands to clean Unicode characters for .txt downloads
    "alpha": "α",  # Lowercase Greek alpha
    "beta": "β",  # Lowercase Greek beta
    "gamma": "γ",  # Lowercase Greek gamma
    "delta": "δ",  # Lowercase Greek delta
    "varepsilon": "ε",  # Variant lowercase epsilon
    "epsilon": "ε",  # Lowercase Greek epsilon
    "zeta": "ζ",  # Lowercase Greek zeta
    "eta": "η",  # Lowercase Greek eta
    "vartheta": "θ",  # Variant lowercase theta
    "theta": "θ",  # Lowercase Greek theta
    "iota": "ι",  # Lowercase Greek iota
    "kappa": "κ",  # Lowercase Greek kappa
    "lambda": "λ",  # Lowercase Greek lambda
    "mu": "μ",  # Lowercase Greek mu
    "nu": "ν",  # Lowercase Greek nu
    "xi": "ξ",  # Lowercase Greek xi
    "pi": "π",  # Lowercase Greek pi
    "rho": "ρ",  # Lowercase Greek rho
    "sigma": "σ",  # Lowercase Greek sigma
    "tau": "τ",  # Lowercase Greek tau
    "upsilon": "υ",  # Lowercase Greek upsilon
    "varphi": "φ",  # Variant lowercase phi
    "phi": "φ",  # Lowercase Greek phi
    "chi": "χ",  # Lowercase Greek chi
    "psi": "ψ",  # Lowercase Greek psi
    "omega": "ω",  # Lowercase Greek omega
    "Gamma": "Γ",  # Uppercase Greek Gamma
    "Delta": "Δ",  # Uppercase Greek Delta
    "Theta": "Θ",  # Uppercase Greek Theta
    "Lambda": "Λ",  # Uppercase Greek Lambda
    "Xi": "Ξ",  # Uppercase Greek Xi
    "Pi": "Π",  # Uppercase Greek Pi
    "Sigma": "Σ",  # Uppercase Greek Sigma
    "Phi": "Φ",  # Uppercase Greek Phi
    "Psi": "Ψ",  # Uppercase Greek Psi
    "Omega": "Ω",  # Uppercase Greek Omega
    "times": "×",  # Multiplication sign
    "cdot": "·",  # Centered dot multiplication
    "div": "÷",  # Division sign
    "pm": "±",  # Plus-minus sign
    "mp": "∓",  # Minus-plus sign
    "neq": "≠",  # Not equal to
    "ne": "≠",  # Short alias for not equal to
    "leq": "≤",  # Less than or equal to
    "le": "≤",  # Short alias for less than or equal to
    "geq": "≥",  # Greater than or equal to
    "ge": "≥",  # Short alias for greater than or equal to
    "approx": "≈",  # Approximately equal to
    "equiv": "≡",  # Equivalent to
    "sim": "∼",  # Similar to
    "propto": "∝",  # Proportional to
    "infty": "∞",  # Infinity symbol
    "partial": "∂",  # Partial derivative symbol
    "nabla": "∇",  # Nabla / gradient operator
    "int": "∫",  # Integral sign
    "sum": "∑",  # Summation sign
    "prod": "∏",  # Product sign
    "in": "∈",  # Element of set
    "notin": "∉",  # Not an element of set
    "subseteq": "⊆",  # Subset or equal to
    "subset": "⊂",  # Proper subset of
    "supseteq": "⊇",  # Superset or equal to
    "supset": "⊃",  # Proper superset of
    "cup": "∪",  # Set union
    "cap": "∩",  # Set intersection
    "varnothing": "∅",  # Empty set variant
    "emptyset": "∅",  # Empty set
    "forall": "∀",  # For all quantifier
    "exists": "∃",  # There exists quantifier
    "neg": "¬",  # Logical NOT
    "land": "∧",  # Logical AND
    "lor": "∨",  # Logical OR
    "oplus": "⊕",  # Direct sum / XOR
    "otimes": "⊗",  # Tensor product
    "perp": "⊥",  # Perpendicular
    "parallel": "∥",  # Parallel
    "angle": "∠",  # Angle symbol
    "degree": "°",  # Degree symbol
    "circ": "∘",  # Function composition / circle
    "cdots": "…",  # Centered ellipsis
    "ldots": "…",  # Lower ellipsis
    "dots": "…",  # Generic ellipsis
    "vdots": "⋮",  # Vertical ellipsis
    "ddots": "⋱",  # Diagonal ellipsis
    "leftrightarrow": "↔",  # Left-right arrow
    "longrightarrow": "→",  # Long right arrow
    "longleftarrow": "←",  # Long left arrow
    "rightarrow": "→",  # Right arrow
    "leftarrow": "←",  # Left arrow
    "to": "→",  # Short alias for right arrow
    "Leftrightarrow": "⇔",  # Double left-right arrow
    "iff": "⇔",  # If and only if
    "Longrightarrow": "⇒",  # Long double right arrow
    "implies": "⇒",  # Implies arrow
    "Rightarrow": "⇒",  # Double right arrow
    "Leftarrow": "⇐",  # Double left arrow
    "mapsto": "↦",  # Maps to arrow
    "therefore": "∴",  # Therefore symbol
    "because": "∵",  # Because symbol
    "ggg": "⋙",  # Very much greater than
    "lll": "⋘",  # Very much less than
    "gg": "≫",  # Much greater than
    "ll": "≪",  # Much less than
    "gtrsim": "≳",  # Greater than or similar to
    "lesssim": "≲",  # Less than or similar to
    "cong": "≅",  # Congruent to
    "simeq": "≃",  # Asymptotically equal to
    "doteq": "≐",  # Approaches the limit
    "triangleq": "≜",  # Equal by definition
    "mid": "|",  # Vertical bar / divides
    "nmid": "∤",  # Does not divide
    "setminus": "∖",  # Unicode set minus (avoids leaving a raw backslash)
    "ast": "*",  # Asterisk operator
    "star": "⋆",  # Star operator
    "bullet": "•",  # Bullet operator
    "prime": "′",  # Derivative prime symbol
    "ell": "ℓ",  # Script small l
    "hbar": "ℏ",  # Reduced Planck constant
    "arcsin": "arcsin",  # Inverse sine function
    "arccos": "arccos",  # Inverse cosine function
    "arctan": "arctan",  # Inverse tangent function
    "sinh": "sinh",  # Hyperbolic sine function
    "cosh": "cosh",  # Hyperbolic cosine function
    "tanh": "tanh",  # Hyperbolic tangent function
    "coth": "coth",  # Hyperbolic cotangent function
    "sin": "sin",  # Sine function
    "cos": "cos",  # Cosine function
    "tan": "tan",  # Tangent function
    "cot": "cot",  # Cotangent function
    "sec": "sec",  # Secant function
    "csc": "csc",  # Cosecant function
    "exp": "exp",  # Exponential function
    "log": "log",  # Logarithm function
    "ln": "ln",  # Natural logarithm function
    "lg": "lg",  # Base-10 logarithm function
    "limsup": "lim sup",  # Limit superior
    "liminf": "lim inf",  # Limit inferior
    "lim": "lim",  # Limit operator
    "sup": "sup",  # Supremum operator
    "inf": "inf",  # Infimum operator
    "max": "max",  # Maximum operator
    "min": "min",  # Minimum operator
    "det": "det",  # Determinant operator
    "dim": "dim",  # Dimension operator
    "ker": "ker",  # Kernel operator
    "deg": "deg",  # Degree operator
    "gcd": "gcd",  # Greatest common divisor
    "arg": "arg",  # Argument operator
    "Pr": "Pr",  # Probability operator
    "pmod": "mod",  # Parenthesized modulo operator
    "bmod": "mod",  # Binary modulo operator
    "mod": "mod",  # Modulo operator
    "quad": "  ",  # Wide horizontal space
    "qquad": "    ",  # Extra-wide horizontal space
}  # End of LaTeX symbol lookup table

SUPERSCRIPT_MAP = str.maketrans(  # Map normal characters to Unicode superscripts
    "0123456789+-=()ni",  # Source characters that have Unicode superscript forms
    "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ",  # Matching Unicode superscript characters
)  # End of superscript translation table

SUBSCRIPT_MAP = str.maketrans(  # Map normal characters to Unicode subscripts
    "0123456789+-=()aehijklmnoprstuvx",  # Source characters that have Unicode subscript forms
    "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ",  # Matching Unicode subscript characters
)  # End of subscript translation table

BLACKBOARD_BOLD_MAP = {  # Map common \mathbb letters to Unicode blackboard bold symbols
    "R": "ℝ",  # Real numbers
    "N": "ℕ",  # Natural numbers
    "Z": "ℤ",  # Integers
    "Q": "ℚ",  # Rational numbers
    "C": "ℂ",  # Complex numbers
}  # End of blackboard bold mapping


def to_unicode_script(content: str, table: dict, fallback_symbol: str) -> str:  # Convert superscript or subscript text to Unicode
    allowed_chars = set(chr(code) for code in table.keys())  # Collect every character supported by the Unicode map
    if all(char in allowed_chars for char in content):  # Check if every character can become Unicode
        return content.translate(table)  # Convert the whole string to Unicode superscript/subscript
    return f"{fallback_symbol}({content})"  # Otherwise keep a clean readable plain-text form


def convert_matrix_env(match: re.Match) -> str:  # Convert LaTeX matrix or cases blocks into readable plain text
    env_name = match.group(1)  # Read the environment name like bmatrix or pmatrix
    body = match.group(2).strip()  # Read the inner rows and columns of the environment
    rows = [row.strip() for row in re.split(r"\\\\", body) if row.strip()]  # Split rows on LaTeX line breaks (\\)
    formatted_rows = []  # Create a list to hold each cleaned row
    for row in rows:  # Loop through each row of the matrix
        cells = [cell.strip() for cell in row.split("&")]  # Split row cells on & alignment markers
        formatted_rows.append(" | ".join(cells))  # Join cells with readable separators
    if env_name == "vmatrix":  # Use vertical bars for determinant matrices
        return " | " + " ; ".join(formatted_rows) + " | "  # Return determinant-style plain text
    if env_name in {"bmatrix", "pmatrix", "matrix"}:  # Use square brackets for regular matrices
        return "[ " + " ; ".join(formatted_rows) + " ]"  # Return bracketed plain text matrix
    return "\n".join(formatted_rows)  # For cases/aligned blocks, join rows on separate lines


def latex_to_unicode(text: str) -> str:  # Convert LaTeX math and Markdown formatting into clean Unicode plain text
    result = text.replace("\r\n", "\n")  # Normalize Windows line endings to standard newlines

    result = re.sub(  # Convert matrix/cases/aligned LaTeX environments to readable text
        r"\\begin\{(bmatrix|pmatrix|vmatrix|matrix|cases|aligned|align\*?)\}(.*?)\\end\{\1\}",  # Match begin...end blocks
        convert_matrix_env,  # Run the helper formatter on each matched block
        result,  # Apply to the full text
        flags=re.DOTALL,  # Allow matching across multiple lines
    )  # Finish converting environments

    result = re.sub(r"\\begin\{[A-Za-z*]+\}(?:\{[^{}]*\})?", "", result)  # Strip any remaining \begin{...} environment tags
    result = re.sub(r"\\end\{[A-Za-z*]+\}", "", result)  # Strip any remaining \end{...} environment tags

    result = re.sub(  # Remove LaTeX bracket-sizing commands completely (including \bigl, \bigr, \left., etc.)
        r"\\(?:left|right|middle|bigl|bigr|bigm|Bigl|Bigr|Bigm|biggl|biggr|biggm|Biggl|Biggr|Biggm|big|Big|bigg|Bigg)(?:\.|(?![A-Za-z]))",  # Avoid leaving stray l/r letters
        "",  # Delete the sizing command only, keeping the bracket after it
        result,  # Apply to the full text
    )  # Finish removing bracket-sizing commands
    result = re.sub(  # Remove layout/display directives that carry no meaning in plain text
        r"\\(?:displaystyle|textstyle|scriptstyle|scriptscriptstyle|notag|nonumber)(?![A-Za-z])",  # Match layout directives
        "",  # Delete them cleanly
        result,  # Apply to the full text
    )  # Finish removing layout directives
    result = re.sub(r"\\label\{[^{}]*\}", "", result)  # Remove LaTeX \label{...} references
    result = re.sub(r"\\tag\{([^{}]*)\}", r"(\1)", result)  # Turn \tag{1} into readable (1)

    result = result.replace(r"^\circ", "°")  # Convert degree exponent syntax to the ° symbol
    result = result.replace(r"\{", "{").replace(r"\}", "}")  # Unescape literal curly braces
    result = result.replace(r"\%", "%").replace(r"\$", "$").replace(r"\&", "&").replace(r"\_", "_")  # Unescape common symbols
    result = re.sub(r"\\[,;:! ]", " ", result)  # Replace thin/medium/negative LaTeX spaces with a normal space
    result = result.replace(r"\\", "\n")  # Turn any leftover LaTeX line break (\\) into a real newline

    result = re.sub(  # Convert \mathbb{R}, \mathbb{N}, etc. to Unicode blackboard bold letters
        r"\\mathbb\{([RNZQC])\}",  # Match supported blackboard bold letters
        lambda m: BLACKBOARD_BOLD_MAP[m.group(1)],  # Replace with the Unicode symbol
        result,  # Apply to the full text
    )  # Finish blackboard bold conversion

    for _ in range(20):  # Repeat until deeply nested fractions, roots, and wrappers are all unwrapped
        updated = re.sub(  # Convert \frac{a}{b}, \dfrac{a}{b}, and \tfrac{a}{b}
            r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}",  # Match innermost numerator and denominator braces
            lambda m: f"({m.group(1)})/({m.group(2)})" if (len(m.group(1)) > 1 or len(m.group(2)) > 1) else f"{m.group(1)}/{m.group(2)}",  # Use clean division format
            result,  # Apply to current text
        )  # Finish fraction pass
        updated = re.sub(  # Convert \sqrt{x} into √(x) or √x
            r"\\sqrt\{([^{}]*)\}",  # Match square root arguments
            lambda m: f"√({m.group(1)})" if len(m.group(1)) > 1 else f"√{m.group(1)}",  # Format with Unicode root symbol
            updated,  # Apply to current text
        )  # Finish square root pass
        updated = re.sub(  # Convert \sqrt[n]{x} into nth-root notation
            r"\\sqrt\[([^\[\]]*)\]\{([^{}]*)\}",  # Match optional root degree and argument
            lambda m: f"{to_unicode_script(m.group(1), SUPERSCRIPT_MAP, '^')}√({m.group(2)})",  # Format as ⁿ√(x)
            updated,  # Apply to current text
        )  # Finish nth-root pass
        updated = re.sub(  # Strip common LaTeX font/style/accent wrappers while keeping their inner text
            r"\\(?:text|textrm|textit|texttt|textsc|textsf|textnormal|mathrm|mathbf|mathit|mathsf|mathtt|mathcal|mathscr|mathfrak|mathbb|textbf|emph|operatorname\*?|boldsymbol|bm|pmb|mbox|hbox|boxed|cancel|bcancel|xcancel|vec|hat|widehat|bar|tilde|widetilde|overline|underline|overbrace|underbrace|check|acute|grave|breve|dot|ddot|dddot|mathring)\{([^{}]*)\}",  # Match wrapper commands
            lambda m: m.group(1),  # Keep only the inner readable text
            updated,  # Apply to current text
        )  # Finish wrapper stripping pass
        updated = re.sub(  # Convert \overset{top}{base} and \underset{bot}{base} cleanly
            r"\\(?:overset|underset|stackrel)\{([^{}]*)\}\{([^{}]*)\}",  # Match stacked expressions
            lambda m: f"{m.group(2)} ({m.group(1)})",  # Keep base text with annotation
            updated,  # Apply to current text
        )  # Finish stacked-command pass
        if updated == result:  # Stop early if nothing changed in this pass
            break  # Exit the loop cleanly
        result = updated  # Save updated text for the next pass

    for command in sorted(LATEX_SYMBOLS, key=len, reverse=True):  # Replace longest commands first so \neq beats \ne
        result = re.sub(rf"\\{command}(?![A-Za-z])", LATEX_SYMBOLS[command], result)  # Replace command with Unicode symbol

    result = re.sub(  # Convert single-character superscripts like x^2 to x² (run before braced fallback)
        r"\^([0-9+\-=()ni])",  # Match ^ followed by one supported character
        lambda m: m.group(1).translate(SUPERSCRIPT_MAP),  # Translate to Unicode superscript
        result,  # Apply to current text
    )  # Finish single-character superscript conversion
    result = re.sub(  # Convert braced superscripts like x^{2} to x² or e^{-st} to e^(-st)
        r"\^\{([^{}]*)\}",  # Match ^{...}
        lambda m: to_unicode_script(m.group(1), SUPERSCRIPT_MAP, "^"),  # Convert to Unicode superscript
        result,  # Apply to current text
    )  # Finish braced superscript conversion
    result = re.sub(  # Convert single-character subscripts like x_1 to x₁ (run before braced fallback)
        r"_([0-9+\-=()aehijklmnoprstuvx])",  # Match _ followed by one supported character
        lambda m: m.group(1).translate(SUBSCRIPT_MAP),  # Translate to Unicode subscript
        result,  # Apply to current text
    )  # Finish single-character subscript conversion
    result = re.sub(  # Convert braced subscripts like x_{1} to x₁ or x_{ab} to x_(ab)
        r"_\{([^{}]*)\}",  # Match _{...}
        lambda m: to_unicode_script(m.group(1), SUBSCRIPT_MAP, "_"),  # Convert to Unicode subscript
        result,  # Apply to current text
    )  # Finish braced subscript conversion

    result = re.sub(r"\$\$(.*?)\$\$", r"\1", result, flags=re.DOTALL)  # Remove $$...$$ display math delimiters
    result = re.sub(r"\\\[(.*?)\\\]", r"\1", result, flags=re.DOTALL)  # Remove \[...\] display math delimiters
    result = re.sub(r"\\\((.*?)\\\)", r"\1", result, flags=re.DOTALL)  # Remove \(...\) inline math delimiters
    result = re.sub(r"(?<!\$)\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\$)", r"\1", result)  # Remove inline $...$ delimiters safely

    result = re.sub(r"\\([A-Za-z]+)", r"\1", result)  # Strip any remaining unknown LaTeX command backslash
    result = result.replace("\\", "")  # Remove any stray leftover backslashes so .txt stays completely clean

    result = re.sub(r"^#{1,6}\s+", "", result, flags=re.MULTILINE)  # Remove Markdown heading hashes (#, ##, etc.)
    result = re.sub(r"\*\*(.*?)\*\*", r"\1", result)  # Remove Markdown bold markers (**text**)
    result = re.sub(r"__(.*?)__", r"\1", result)  # Remove Markdown underscore bold markers (__text__)
    result = re.sub(r"`([^`]+)`", r"\1", result)  # Remove inline code backticks (`code`)

    result = re.sub(r"[ \t]+\n", "\n", result)  # Trim trailing spaces from the end of each line
    result = re.sub(r"\n{3,}", "\n\n", result)  # Collapse excessive blank lines down to at most one blank line
    return result.strip()  # Return the clean Unicode plain text


def format_math_for_streamlit(markdown_text: str) -> str:  # Put every $$ delimiter on its own line with blank lines around it
    def isolate_block(match: re.Match) -> str:  # Format one matched $$...$$ math block cleanly
        inner = match.group(1).strip()  # Trim extra spaces/newlines inside the math block
        return f"\n\n$$\n{inner}\n$$\n\n"  # Place each $$ on its own line with blank lines above and below

    formatted = re.sub(r"\$\$(.*?)\$\$", isolate_block, markdown_text, flags=re.DOTALL)  # Normalize every display math block
    formatted = re.sub(r"\n{3,}", "\n\n", formatted)  # Collapse extra blank lines to a single blank line
    return formatted.strip()  # Return the Streamlit-safe Markdown text


def build_html_document(markdown_text: str, page_title: str) -> str:  # Wrap Markdown and LaTeX inside a self-rendering HTML page
    safe_title = html.escape(page_title)  # Escape special HTML characters in the page title
    safe_markdown = markdown_text.replace("</script", "<\\/script")  # Prevent raw content from closing the script tag early
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{safe_title}</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      max-width: 860px;
      margin: 40px auto;
      padding: 0 24px 60px;
      line-height: 1.65;
      color: #1f2937;
      background-color: #ffffff;
    }}
    h1, h2, h3 {{ color: #111827; margin-top: 1.5em; }}
    code {{ background: #f3f4f6; padding: 2px 6px; border-radius: 4px; font-size: 0.95em; }}
    pre {{ background: #f3f4f6; padding: 14px; border-radius: 8px; overflow-x: auto; }}
    blockquote {{ border-left: 4px solid #cbd5e1; margin: 1em 0; padding-left: 16px; color: #475569; }}
    table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
    th, td {{ border: 1px solid #d1d5db; padding: 8px 12px; text-align: left; }}
    .katex-display {{ overflow-x: auto; padding: 8px 0; }}
  </style>
</head>
<body>
  <main id="content"></main>
  <script id="raw-markdown" type="text/plain">{safe_markdown}</script>
  <script src="https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
  <script>
    const raw = document.getElementById("raw-markdown").textContent; // Read the original Markdown + LaTeX text
    const mathBlocks = []; // Save LaTeX segments temporarily so Markdown does not alter underscores or backslashes
    const protectedText = raw.replace(
      /\\$\\$[\\s\\S]+?\\$\\$|\\\\\\[[\\s\\S]+?\\\\\\]|\\\\\\([\\s\\S]+?\\\\\\)|\\$(?!\\s)([^$\\n]+?)(?<!\\s)\\$/g,
      (match) => {{
        const token = `@@MATH_BLOCK_${{mathBlocks.length}}@@`; // Create a unique placeholder token
        mathBlocks.push(match); // Store the original LaTeX formula
        return token; // Replace the formula with the placeholder while Markdown renders
      }}
    );
    let renderedHtml = marked.parse(protectedText); // Convert Markdown headings, lists, bold text, and tables to HTML
    mathBlocks.forEach((formula, index) => {{
      renderedHtml = renderedHtml.replace(`@@MATH_BLOCK_${{index}}@@`, () => formula); // Restore each original LaTeX formula
    }});
    const container = document.getElementById("content"); // Select the main container element
    container.innerHTML = renderedHtml; // Insert the rendered HTML into the page
    renderMathInElement(container, {{
      delimiters: [
        {{ left: "$$", right: "$$", display: true }},
        {{ left: "\\\\[", right: "\\\\]", display: true }},
        {{ left: "\\\\(", right: "\\\\)", display: false }},
        {{ left: "$", right: "$", display: false }}
      ],
      throwOnError: false // Keep rendering smoothly even if a formula has a minor typo
    }});
  </script>
</body>
</html>
"""  # Return the complete standalone HTML file contents


def extract_text_from_upload(uploaded_file) -> str:  # Define a helper function to extract text from a PDF or TXT upload
    file_suffix = Path(uploaded_file.name).suffix.lower()  # Get the lowercase file extension (like .pdf or .txt)
    if file_suffix == ".pdf":  # Check if the uploaded file is a PDF document
        reader = PdfReader(uploaded_file)  # Open the uploaded PDF file with pypdf
        pages_text = [page.extract_text() or "" for page in reader.pages]  # Pull text from every page (use empty string if None)
        return "\n".join(pages_text)  # Join all page texts together separated by new lines
    raw_bytes = uploaded_file.getvalue()  # Read the raw bytes of the uploaded .txt file
    return raw_bytes.decode("utf-8", errors="replace")  # Decode the bytes into readable UTF-8 text safely


def build_prompt(notes_text: str, include_summary: bool, include_quiz: bool, num_questions: int) -> str:  # Build the Gemini prompt from user choices
    if include_summary and include_quiz:  # Case 1: The user checked both Summary and Quiz
        instructions = (  # Write instructions asking Gemini for both parts
            "Using the notes below, create a well-structured Markdown response with two sections:\n"  # Ask for Markdown with two sections
            "1. Summary: A clear, concise revision summary highlighting key concepts and important takeaways.\n"  # Describe the summary section
            f"2. Quiz: Exactly {num_questions} practice questions ordered from easy to hard, followed by a complete Answer Key at the end."  # Describe the quiz section with chosen count
        )  # Finish combining the instructions for both options
    elif include_summary:  # Case 2: The user checked only Summary
        instructions = (  # Write instructions asking Gemini for only a summary
            "Using the notes below, create a clear, concise, well-structured Markdown summary "  # Ask for a Markdown summary
            "highlighting the key concepts, main points, and important takeaways."  # Specify what to include in the summary
        )  # Finish combining the instructions for summary only
    else:  # Case 3: The user checked only Quiz
        instructions = (  # Write instructions asking Gemini for only a quiz
            f"Using the notes below, create a quiz in Markdown with exactly {num_questions} questions, "  # Ask for the exact number of questions
            "ordered by increasing difficulty from easy to hard, and include a complete Answer Key at the very end."  # Ask for ordering and an answer key
        )  # Finish combining the instructions for quiz only
    math_rule = "\nAlways put every display math delimiter ($$) on its own separate line with a blank line above and below it."  # Keep Streamlit math blocks valid
    return f"{instructions}{math_rule}\n\nNotes:\n{notes_text}"  # Combine the instructions, math rule, and extracted notes into one prompt string


MODEL_FALLBACK_ORDER = [  # List of Gemini models to try in exact order if one fails or times out
    "gemini-3-flash-preview",  # First choice fast model
    "gemini-3.1-flash-lite",  # Second choice lightweight fallback
    "gemini-3.5-flash-lite",  # Third choice lightweight fallback
    "gemini-helium",  # Fourth choice fallback model
]  # End of fallback model list


def classify_fallback_error(model_errors: list) -> str:  # Pick a friendly message based on the actual errors returned
    combined_errors = " ".join(err for _, err in model_errors).lower()  # Combine all error messages in lowercase for checking
    if any(token in combined_errors for token in ("503", "429", "resource_exhausted", "rate limit", "quota", "overloaded", "unavailable")):  # Traffic or rate-limit errors
        return "Too much traffic right now, please try again in a moment."  # Friendly message for 503/429 traffic issues
    if any(token in combined_errors for token in ("401", "403", "api key", "api_key", "unauthenticated", "unauthorized", "permission_denied", "invalid key")):  # Auth or key errors
        return "API key error: Please check that GEMINI_API_KEY is valid and properly configured."  # Friendly message for key problems
    return "Something went wrong while generating your response. Please try again."  # General fallback error message


def create_gemini_client() -> genai.Client:  # Define a helper function to create a configured Gemini client
    api_key = get_gemini_api_key()  # Read GEMINI_API_KEY from st.secrets first, then local .env
    return genai.Client(  # Create the client with the resolved API key
        api_key=api_key,  # Pass the key explicitly so Streamlit Cloud secrets work seamlessly
        http_options=types.HttpOptions(  # Configure HTTP request options for Gemini calls
            timeout=30000,  # Wait up to 30,000 ms (30 seconds) per model so fallback happens quickly
            retry_options=types.HttpRetryOptions(attempts=1),  # Try each model only once before falling back
        ),  # Finish HTTP options configuration
    )  # Return the configured Gemini client


st.set_page_config(page_title="summary&quiz", layout="centered")  # Set the browser tab title and page layout
st.title("summary&quiz")  # Display the main webpage title as summary&quiz

uploaded_file = st.file_uploader(  # Add a file upload box for the user
    "Upload your study file (.pdf or .txt)",  # Label shown above the upload box
    type=["pdf", "txt"],  # Allow only PDF and plain text files
)  # Finish configuring the file uploader

st.subheader("What would you like to generate?")  # Add a heading above the checklist options
include_summary = st.checkbox("Summary", value=True)  # Add a checkbox for Summary (checked by default)
include_quiz = st.checkbox("Quiz", value=True)  # Add a checkbox for Quiz (checked by default)

if not include_summary and not include_quiz:  # Check if neither Summary nor Quiz is selected
    st.warning("Please select at least one option (Summary or Quiz).")  # Show a warning when both boxes are unchecked

with st.expander("Advanced Options"):  # Create a collapsible Advanced Options section
    num_questions = st.number_input(  # Add a number picker for quiz question count
        "Number of questions in the quiz",  # Label shown for the number input
        min_value=1,  # Prevent choosing fewer than 1 question
        max_value=50,  # Set a sensible upper limit of 50 questions
        value=10,  # Default number of questions is 10
        step=1,  # Increase or decrease by 1 question at a time
    )  # Finish configuring the number input

generate_clicked = st.button("Generate", type="primary")  # Add a primary button labeled Generate

if generate_clicked:  # Run the main logic only after the user clicks Generate
    if uploaded_file is None:  # Check if the user forgot to upload a file
        st.warning("Please upload a .pdf or .txt file first.")  # Warn the user to upload a file
    elif not include_summary and not include_quiz:  # Check again that at least one checkbox is selected
        st.warning("Please check Summary, Quiz, or both before generating.")  # Remind the user to choose an option
    else:  # Proceed when both a file is uploaded and at least one option is checked
        try:  # Safely try extracting text from the uploaded file
            extracted_text = extract_text_from_upload(uploaded_file)  # Read text from the PDF or TXT file
        except Exception as extract_error:  # Catch any problem while reading the file
            extracted_text = ""  # Set extracted text to empty so we do not call Gemini
            st.error(f"Could not read the uploaded file: {extract_error}")  # Show a clear error message on the webpage

        if not extracted_text.strip():  # Check if the extracted text is empty or only whitespace
            st.error("No readable text was found in the uploaded file.")  # Tell the user nothing could be extracted
        else:  # Continue when we have readable text
            word_count = len(extracted_text.split())  # Count how many words are in the extracted text
            if word_count < 100:  # Check if the file has fewer than 100 words
                st.warning(  # Show a warning about the short file on the webpage
                    f"Warning: Your file only contains {word_count} words (less than 100 words). "  # Report the word count
                    "The generated summary or quiz may be limited."  # Explain why this matters
                )  # Finish showing the short-file warning

            prompt = build_prompt(  # Build the prompt based on the user's selections
                notes_text=extracted_text,  # Pass the extracted text from the uploaded file
                include_summary=include_summary,  # Pass whether Summary is checked
                include_quiz=include_quiz,  # Pass whether Quiz is checked
                num_questions=int(num_questions),  # Pass the number of quiz questions as an integer
            )  # Finish building the prompt

            client = create_gemini_client()  # Create the Gemini client with 30s timeout and attempts=1 per model
            result_text = None  # Initialize the result variable before trying any model
            used_model = None  # Track which model succeeded so we can display it in a caption
            model_errors = []  # Record each failed model and its exact error for technical details

            with st.spinner("Generating with Gemini..."):  # Show a loading spinner while trying the fallback models
                for model_name in MODEL_FALLBACK_ORDER:  # Loop through each model in the exact priority order
                    try:  # Safely try calling the current model
                        interaction = client.interactions.create(  # Send the prompt to the current Gemini model
                            model=model_name,  # Pass the model currently being attempted
                            input=prompt,  # Send our combined prompt and extracted text
                        )  # Finish the API request
                        candidate_text = interaction.output_text  # Read the generated text from Gemini's response
                        if candidate_text and candidate_text.strip():  # Check that the model returned non-empty text
                            result_text = candidate_text  # Save the successful output
                            used_model = model_name  # Record which model produced this output
                            break  # Stop trying fallback models because we got a valid response
                        model_errors.append((model_name, "Empty response returned by model."))  # Log empty output as a failure
                    except Exception as api_error:  # Catch timeouts or any API error from the current model
                        model_errors.append((model_name, str(api_error)))  # Save the exact error message for this model
                        continue  # Automatically move on to the next model in the list

            if result_text and used_model:  # Check if any model succeeded with non-empty text
                st.session_state["generated_output"] = result_text  # Store the raw result so dropdown changes keep it
                st.session_state["plain_text_output"] = latex_to_unicode(result_text)  # Pre-convert to Unicode once with no extra API call
                st.session_state["base_filename"] = Path(uploaded_file.name).stem  # Save the original filename without extension
                st.session_state["used_model"] = used_model  # Save the winning model name to show in the caption
            else:  # Run this block only if all models in the fallback list failed
                st.session_state.pop("generated_output", None)  # Clear any old raw output from session state
                st.session_state.pop("plain_text_output", None)  # Clear any old plain-text output from session state
                st.session_state.pop("used_model", None)  # Clear any old model caption from session state
                st.error(classify_fallback_error(model_errors))  # Show a clean user-facing error based on the actual error type
                with st.expander("Technical details"):  # Add a collapsed expander listing every failed model and error
                    for failed_model, err_text in model_errors:  # Loop through each model that was tried
                        st.markdown(f"- **`{failed_model}`**: `{err_text}`")  # Show the exact error returned by that model

if "generated_output" in st.session_state:  # Display the saved result if one is available in session state
    saved_output = st.session_state["generated_output"]  # Load the saved Markdown/LaTeX result from session state
    saved_plain_text = st.session_state.get("plain_text_output") or latex_to_unicode(saved_output)  # Load cached Unicode text
    base_filename = st.session_state.get("base_filename", "summary_and_quiz")  # Load the base filename for downloading
    saved_model = st.session_state.get("used_model", "")  # Load the name of the model that generated this result

    st.subheader("Result")  # Add a heading above the generated result
    st.markdown(format_math_for_streamlit(saved_output))  # Put each $$ on its own line so Streamlit renders multi-line math cleanly
    if saved_model:  # Show which model succeeded at the bottom of the output
        st.caption(f"Generated with: {saved_model}")  # Display the winning model name in a subtle caption

    file_format = st.selectbox(  # Add a dropdown menu to pick the download file format
        "Choose download format",  # Label shown above the dropdown
        options=[".md", ".txt", ".html"],  # Provide Markdown (.md), plain text (.txt), and HTML (.html) options
    )  # Finish configuring the format dropdown

    if file_format == ".md":  # Prepare Markdown file data when .md is selected
        download_data = saved_output  # Keep the original Markdown and LaTeX text
        mime_type = "text/markdown"  # Set MIME type for Markdown files
    elif file_format == ".txt":  # Prepare Unicode plain-text data when .txt is selected
        download_data = saved_plain_text  # Use the locally converted Unicode plain text (no second API call)
        mime_type = "text/plain"  # Set MIME type for plain text files
    else:  # Prepare rendered HTML file data when .html is selected
        download_data = build_html_document(saved_output, f"{base_filename} - summary&quiz")  # Wrap in HTML with marked.js + KaTeX
        mime_type = "text/html"  # Set MIME type for HTML files

    download_name = f"{base_filename}_output{file_format}"  # Build the output filename with the chosen extension

    st.download_button(  # Add a button so the user can download the result
        label=f"Download as {file_format}",  # Show the chosen format on the button label
        data=download_data,  # Supply the formatted content for the selected download type
        file_name=download_name,  # Set the filename for the downloaded file
        mime=mime_type,  # Tell the browser the file type being downloaded
    )  # Finish configuring the download button
