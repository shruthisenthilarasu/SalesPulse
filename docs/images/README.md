# Screenshots and Diagrams

Place architecture diagrams and dashboard screenshots here.

## Required Images

1. **architecture-overview.png**: High-level architecture diagram showing component relationships
2. **dashboard-screenshot.png**: Streamlit dashboard showing KPIs, trends, and channel breakdowns
3. **data-flow-diagram.png**: Detailed data flow from ingestion to visualization

## Generating Diagrams

You can create these using:
- **Mermaid** (convert to PNG)
- **draw.io** / **diagrams.net**
- **Python diagrams library** (graphviz, matplotlib)
- **Screen capture** for dashboard screenshots

## Example Mermaid Code for Architecture

```mermaid
graph TB
    A[CLI Layer] --> B[Ingestion]
    A --> C[Transform]
    A --> D[Storage]
    B --> C
    C --> D
    D --> E[Analytics]
    D --> F[SQL Interface]
    D --> G[Dashboard]
```

