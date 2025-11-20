# AVICAST Documentation Index

This directory contains comprehensive technical documentation for the AVICAST Biodiversity CRM System.

---

## **📚 Available Documentation**

### **1. AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md**
> **Purpose**: Complete system architecture and functional specification  
> **Audience**: System administrators, developers, project managers  
> **Length**: ~1,150 lines

**What's Inside**:
- System architecture overview
- Authentication & login system
- Admin System (Super Admin Portal)
- Main Application (Operational Portal)
- Cross-module integration
- Data flow & workflows
- Technical implementation details

**Use This When**:
- Understanding the overall system architecture
- Implementing new features
- Onboarding new team members
- Planning system enhancements

---

### **2. AVICAST_ADDITIONAL_DETAILS.md**
> **Purpose**: Granular sub-features and detailed technical implementations  
> **Audience**: Developers, technical leads  
> **Length**: ~500 lines

**What's Inside**:
- Admin System sub-features (bulk actions, credentials, permissions)
- Main Application sub-features (families, imports, batch processing)
- Analytics print & download functionality
- Weather alert system details
- Data request system workflow

**Use This When**:
- Implementing specific sub-features
- Understanding advanced workflows
- Troubleshooting specific functionality
- Extending existing features

---

### **3. Other Documentation Files**

The `docs/` directory also contains other important documentation:

- **AGENTS.md**: Development guidelines, setup instructions, file organization rules
- **TECHNICAL_AUDIT_REPORT.md**: Technology stack and feature overview
- **USER_STORIES.md**: User personas and requirements
- **DEPLOYMENT_GUIDE_CENRO.md**: Deployment instructions
- **SITE_MANAGEMENT_FINAL.md**: Site management architecture

---

## **🚀 Quick Start**

### **For New Developers**:
1. Start with `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` (Sections 1-2)
2. Review `AGENTS.md` for development setup
3. Study your assigned module in detail from the main documentation

### **For System Administrators**:
1. Read `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` (Sections 3-4)
2. Review `AVICAST_ADDITIONAL_DETAILS.md` (Section 1 - Admin System)
3. Refer to `DEPLOYMENT_GUIDE_CENRO.md` for deployment

### **For Feature Developers**:
1. Reference `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` for architecture
2. Deep dive into `AVICAST_ADDITIONAL_DETAILS.md` for implementation details
3. Check `AGENTS.md` for coding standards

---

## **📝 Documentation Structure**

```
docs/
├── AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md  ← Main system documentation
├── AVICAST_ADDITIONAL_DETAILS.md             ← Sub-features & details
├── AGENTS.md                                  ← Development guidelines
├── TECHNICAL_AUDIT_REPORT.md                 ← Tech stack overview
├── USER_STORIES.md                           ← User requirements
├── DEPLOYMENT_GUIDE_CENRO.md                 ← Deployment guide
└── SITE_MANAGEMENT_FINAL.md                  ← Site architecture
```

---

## **🔄 Keeping Documentation Updated**

When making significant changes to the system:

1. **Update Main Documentation**: Modify relevant sections in `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md`
2. **Add Technical Details**: If adding new sub-features, update `AVICAST_ADDITIONAL_DETAILS.md`
3. **Update Setup Instructions**: Modify `AGENTS.md` if setup changes
4. **Version Control**: Update version numbers and last modified dates

---

## **❓ Which Documentation Should I Read?**

### **"I want to understand the overall system..."**
→ Read `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` (all sections)

### **"I need to implement a specific feature..."**
→ Read `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` (feature section) + `AVICAST_ADDITIONAL_DETAILS.md` (relevant sub-feature)

### **"I'm setting up the development environment..."**
→ Read `AGENTS.md` (sections 1-4)

### **"I want to deploy the system..."**
→ Read `DEPLOYMENT_GUIDE_CENRO.md`

### **"I need to understand a specific module..."**
→ Read `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` (Section 3 or 4 for that module)

---

## **📞 Questions or Updates?**

For documentation updates or questions:
1. Review existing documentation first
2. Check if the information exists in another file
3. Update documentation when making code changes
4. Keep documentation files under version control

---

**Last Updated**: January 2025  
**Maintained By**: AVICAST Development Team
