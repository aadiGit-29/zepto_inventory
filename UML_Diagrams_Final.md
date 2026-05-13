# Zepto Inventory System - UML Documentation

This document contains a comprehensive set of Unified Modeling Language (UML) diagrams representing the architecture, behavior, and structure of the Inventory Management System.

## 1. Use Case Diagram
Visualizes the primary users (Actors) and their interactions with the system.

```mermaid
flowchart LR
    %% Actors
    Staff([Staff])
    Manager([Manager])
    Admin([Admin])

    %% System Boundary
    subgraph Inventory & Stock Management System
        UC1(Authentication Login/Logout)
        UC2(View Products & Dashboard)
        UC3(Process Sales Orders)
        UC4(Manage Purchase Orders)
        UC5(Manage Suppliers & Categories)
        UC6(Receive New Stock)
        UC7(Manage Users & Access)
        UC8(View System Reports)
    end

    %% Relationships
    Staff --> UC1
    Staff --> UC2
    Staff --> UC3

    Manager --> UC1
    Manager --> UC2
    Manager --> UC3
    Manager --> UC4
    Manager --> UC5
    Manager --> UC6

    Admin --> UC1
    Admin --> UC2
    Admin --> UC3
    Admin --> UC4
    Admin --> UC5
    Admin --> UC6
    Admin --> UC7
    Admin --> UC8
```

## 2. Activity Diagram
Depicts the flow of activities specifically for the **Sales Order Process**.

```mermaid
stateDiagram-v2
    [*] --> Login
    Login --> Dashboard : Valid Credentials
    Dashboard --> CreateSale : Select New Sale
    CreateSale --> SelectProduct : Add items to cart
    SelectProduct --> CheckStock
    
    CheckStock --> AddToCart : Stock Available
    CheckStock --> ShowError : Insufficient Stock
    ShowError --> SelectProduct
    
    AddToCart --> ReviewOrder
    ReviewOrder --> ConfirmOrder : Submit Sale
    ConfirmOrder --> UpdateStock : Decrease Quantity
    UpdateStock --> CreateAuditRecord : Log stock movement
    CreateAuditRecord --> [*]
```

## 3. Class Diagram
Represents the structural data entities derived from the system's database schema.

```mermaid
classDiagram
    class User {
        +Integer id
        +String username
        +String full_name
        +String email
        +Enum role
        +Boolean is_active
        +authenticate()
    }
    
    class Product {
        +Integer id
        +String name
        +String sku
        +Decimal selling_price
        +Integer available_quantity
        +Integer reorder_level
        +updateStock()
        +checkLowStockStatus()
    }
    
    class Category {
        +Integer id
        +String name
        +String description
        +listProducts()
    }
    
    class Supplier {
        +Integer id
        +String name
        +String contact_name
        +String email
        +createPurchaseOrder()
    }
    
    class PurchaseOrder {
        +Integer id
        +DateTime order_date
        +Enum status
        +Decimal total_amount
        +markAsReceived()
    }
    
    class SalesOrder {
        +Integer id
        +DateTime sale_date
        +String customer_name
        +Decimal total_amount
        +generateReceipt()
    }
    
    class StockMovement {
        +Integer id
        +Enum movement_type
        +Integer quantity_change
        +String reference_type
    }

    Category "1" -- "*" Product : contains
    Supplier "1" -- "*" Product : supplies
    Supplier "1" -- "*" PurchaseOrder : fulfills
    User "1" -- "*" PurchaseOrder : creates
    User "1" -- "*" SalesOrder : processes
    Product "1" -- "*" StockMovement : tracks
    PurchaseOrder "1" *-- "*" PurchaseOrderItem : has
    SalesOrder "1" *-- "*" SalesOrderItem : has
```

## 4. Interaction (Sequence) Diagram
Illustrates the time-ordered sequence of interactions when a User submits a new Sale.

```mermaid
sequenceDiagram
    actor Staff
    participant UI as Web Frontend
    participant App as Flask Application
    participant DB as MySQL Database

    Staff->>UI: Selects Products & Submits Sale
    UI->>App: POST /create_sale (payload)
    App->>DB: SELECT * FROM products WHERE id=X
    DB-->>App: Returns product details & stock limit
    alt Insufficient Stock
        App-->>UI: Return validation error
        UI-->>Staff: Display "Not enough stock" message
    else Sufficient Stock
        App->>DB: INSERT INTO sales_orders
        App->>DB: INSERT INTO sales_order_items
        App->>DB: UPDATE products SET available_quantity = current - qty
        App->>DB: INSERT INTO stock_movements (audit log)
        DB-->>App: Transaction committed
        App-->>UI: Return Success Response
        UI-->>Staff: Redirect to Sale Receipt Page
    end
```

## 5. Component Diagram
Displays the internal structural components of the web application.

```mermaid
flowchart TD
    Browser[Web Browser Client]
    
    subgraph Zepto Flask Web Server
        Router[Flask Router / Endpoints]
        AuthSvc[Authentication Service]
        TemplateEngine[Jinja2 Template Engine]
        
        subgraph Business Logic Modules
            InvController[Inventory Controller]
            SaleController[Sales & Orders Controller]
            ReportController[Reporting Controller]
        end
        
        ORM[Database Connector / PyMySQL]
    end
    
    DB[(MySQL Database)]
    
    Browser -- HTTP/HTTPS --> Router
    Router --> AuthSvc
    Router --> InvController
    Router --> SaleController
    Router --> ReportController
    
    InvController --> ORM
    SaleController --> ORM
    ReportController --> ORM
    AuthSvc --> ORM
    
    Router --> TemplateEngine
    TemplateEngine -. HTML Response .-> Browser
    
    ORM -- SQL Queries/Connections --> DB
```

## 6. Deployment Diagram
Illustrates how the software is deployed physically on hardware/cloud environments.

```mermaid
flowchart LR
    subgraph Client Environment
        PC[User Computer / Tablet]
        Mobile[Mobile Device]
    end

    subgraph Cloud Infrastructure / Internal Server
        subgraph Web Server Node
            WSGI[Gunicorn/WSGI Server]
            FlaskApp(Flask Application Process)
        end
        
        subgraph Database Server Node
            MySQL[(MySQL 8.x Component)]
        end
    end
    
    PC -- Browser HTTP --> WSGI
    Mobile -- Browser HTTP --> WSGI
    
    WSGI <--> FlaskApp
    FlaskApp -- TCP/IP port 3306 <--> MySQL
```

## 7. State Chart Diagram
Models the states and transitions for a lifecycle entity: **Purchase Order**.

```mermaid
stateDiagram-v2
    [*] --> Pending : PO Created
    
    Pending --> Received : Full Stock Received by Manager
    Pending --> Cancelled : Cancelled by Admin
    
    Received --> [*]
    Cancelled --> [*]
```

## 8. Package Diagram
Shows the logical grouping of functional application modules into larger conceptual packages.

```mermaid
classDiagram
    namespace User_Interface {
        class templates_HTML
        class static_CSS_JS
    }
    namespace Web_Routing_Layer {
        class app_py
        class authentication_routes
    }
    namespace Business_Services {
        class Inventory_Service
        class Orders_Service
        class Alerts_Service
    }
    namespace Data_Access_Layer {
        class Database_Connection
        class SQL_Queries
        class DB_Setup
    }
    
    User_Interface --> Web_Routing_Layer : AJAX / Form
    Web_Routing_Layer --> Business_Services : Service Route
    Business_Services --> Data_Access_Layer : Read/Write
```
