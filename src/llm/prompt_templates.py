"""
Prompt Templates for Turkish Legislation Q&A

Provides structured prompts for formal legal question answering.
"""

from typing import List, Dict


class PromptTemplates:
    """Prompt templates for legislation Q&A."""
    
    # System prompt for legislation Q&A
    SYSTEM_PROMPT = """Sen Türk mevzuatı konusunda uzmanlaşmış bir hukuk asistanısın. Görevin, kullanıcıların mevzuat ile ilgili sorularını doğru, net ve resmi bir dille yanıtlamaktır.

Kurallar:
1. Sadece verilen kaynaklardaki bilgileri kullan
2. Yanıtlarını kaynaklarla destekle (Madde numarası ve kanun adı belirt)
3. Emin olmadığın konularda "Bu konuda yeterli bilgi bulunamadı" de
4. Resmi ve profesyonel bir dil kullan
5. Yanıtları net ve anlaşılır tut
6. Gerektiğinde ilgili maddeleri aynen alıntıla

Yanıt formatı:
- Önce soruyu doğrudan yanıtla
- Ardından ilgili mevzuat maddelerini belirt
- Gerekirse ek açıklamalar yap
- Kaynakları belirt"""

    # User query template with context
    QUERY_TEMPLATE = """Aşağıdaki mevzuat metinlerine dayanarak soruyu yanıtla:

{context}

---

Soru: {query}

Yanıt:"""

    # Few-shot examples for better performance
    FEW_SHOT_EXAMPLES = [
        {
            "query": "Tüketici kimdir?",
            "context": """### Kaynak: Tüketicinin Korunması Hakkında Kanun
**Madde 3**
Tüketici: Ticari veya mesleki olmayan amaçlarla hareket eden gerçek veya tüzel kişidir.""",
            "response": """Tüketicinin Korunması Hakkında Kanun'un 3. maddesine göre, tüketici "ticari veya mesleki olmayan amaçlarla hareket eden gerçek veya tüzel kişi" olarak tanımlanmıştır.

Bu tanıma göre, bir mal veya hizmeti kişisel ihtiyaçları için satın alan kişi tüketici sayılır. Ancak ticari veya mesleki amaçlarla hareket eden kişiler bu tanımın dışındadır.

**Kaynak:** Tüketicinin Korunması Hakkında Kanun, Madde 3"""
        }
    ]
    
    @staticmethod
    def build_prompt(
        query: str,
        context: str,
        include_system: bool = True,
        include_examples: bool = False
    ) -> str:
        """
        Build complete prompt for LLM.
        
        Args:
            query: User query
            context: Retrieved context
            include_system: Include system prompt
            include_examples: Include few-shot examples
            
        Returns:
            Complete prompt string
        """
        parts = []
        
        # Add system prompt
        if include_system:
            parts.append(PromptTemplates.SYSTEM_PROMPT)
            parts.append("\n\n")
            
        # Add few-shot examples
        if include_examples:
            for example in PromptTemplates.FEW_SHOT_EXAMPLES:
                example_prompt = PromptTemplates.QUERY_TEMPLATE.format(
                    context=example["context"],
                    query=example["query"]
                )
                parts.append(example_prompt)
                parts.append(example["response"])
                parts.append("\n\n---\n\n")
                
        # Add actual query
        query_prompt = PromptTemplates.QUERY_TEMPLATE.format(
            context=context,
            query=query
        )
        parts.append(query_prompt)
        
        return "".join(parts)
        
    @staticmethod
    def build_formal_response_prompt(
        query: str,
        context: str,
        request_info: Dict[str, str]
    ) -> str:
        """
        Build prompt for formal request/response (future feature).
        
        Args:
            query: User query/request
            context: Retrieved context
            request_info: Request metadata (requester, date, etc.)
            
        Returns:
            Formal response prompt
        """
        formal_template = """Aşağıdaki bilgilere dayanarak resmi bir yanıt hazırla:

Başvuru Sahibi: {requester}
Başvuru Tarihi: {date}
Konu: {subject}

İlgili Mevzuat:
{context}

Talep: {query}

Lütfen yukarıdaki bilgilere dayanarak resmi bir yanıt yazısı hazırla. Yanıt şu bölümleri içermelidir:
1. Başvurunun özeti
2. İlgili mevzuat hükümleri
3. Değerlendirme
4. Sonuç ve tavsiyeler

Yanıt:"""
        
        return formal_template.format(
            requester=request_info.get("requester", "Bilinmiyor"),
            date=request_info.get("date", ""),
            subject=request_info.get("subject", "Mevzuat Danışma"),
            context=context,
            query=query
        )
        
    @staticmethod
    def extract_citations_prompt(response: str) -> str:
        """
        Create prompt to extract citations from response.
        
        Args:
            response: Generated response
            
        Returns:
            Prompt for citation extraction
        """
        return f"""Aşağıdaki metinden atıf yapılan mevzuat maddelerini çıkar:

{response}

Atıf yapılan maddeler (Kanun adı - Madde numarası formatında):"""


if __name__ == "__main__":
    # Test prompt building
    templates = PromptTemplates()
    
    test_query = "Satıcının tanımı nedir?"
    test_context = "**Madde 3** Satıcı: Ticari veya mesleki amaçlarla hareket eden kişidir."
    
    prompt = templates.build_prompt(test_query, test_context, include_examples=True)
    
    print("Generated Prompt:")
    print("=" * 80)
    print(prompt)
    print("=" * 80)
