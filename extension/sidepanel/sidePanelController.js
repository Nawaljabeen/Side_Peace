import { MAX_QUERY_LENGTH } from "../shared/constants.js";

export function validateQuestion(text) {
  if (!text) {
    return "Please type a question.";
  }
  if (text.length > MAX_QUERY_LENGTH) {
    return `Question is too long (max ${MAX_QUERY_LENGTH} characters).`;
  }
  return null;
}

export class SidePanelController {
  constructor(bridge, elements) {
    this.bridge = bridge;
    this.input = elements.input;
    this.submitButton = elements.submitButton;
    this.messageArea = elements.messageArea;
    this.answerArea = elements.answerArea;
    this.latestRequestId = 0;
  }

  async handleUserSubmit() {
    const text = this.input.value.trim();
    const requestId = ++this.latestRequestId; // any submit invalidates a reply that is still in flight
    this.answerArea.textContent = "";
    this.submitButton.disabled = false; // nothing is in flight any more; a valid text disables it again below
    const problem = validateQuestion(text);
    if (problem) {
      this.renderError(problem);
      return;
    }
    this.messageArea.textContent = "";
    this.submitButton.disabled = true;
    try {
      const answer = await this.bridge.sendQuery(text);
      if (this.#isCurrent(requestId)) {
        this.renderResponse(answer);
      }
    } catch (error) {
      console.error("Side query failed", error);
      if (this.#isCurrent(requestId)) {
        this.renderError("Could not reach the SidePeace server. Please try again.");
      }
    } finally {
      if (this.#isCurrent(requestId)) {
        this.submitButton.disabled = false;
      }
    }
  }

  renderResponse(answer) {
    this.answerArea.textContent = answer;
  }

  renderError(message) {
    this.messageArea.textContent = message;
  }

  #isCurrent(requestId) {
    return requestId === this.latestRequestId;
  }
}
